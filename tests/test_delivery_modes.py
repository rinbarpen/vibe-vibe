"""Exercise mode checkpoints against an actual Git checkout and local rendering."""
import json
from pathlib import Path
import subprocess
import sys

import pytest


MANIFEST = Path(__file__).resolve().parents[1] / "manifests/vibe-coding"
SCRIPT = MANIFEST / "scripts/delivery_mode.py"
EXAMPLE = MANIFEST / "references/delivery-mode.example.json"


@pytest.fixture
def checkout(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init", "--quiet", "--initial-branch=main")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    git("config", "commit.gpgsign", "false")
    git("config", "maintenance.auto", "false")
    git("commit", "--quiet", "--allow-empty", "-m", "base")
    git("switch", "--quiet", "-c", "task/notification-settings")
    record = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    record["git"]["base"] = git("rev-parse", "HEAD")
    return tmp_path, record, git


def run(checkout, command, *args):
    root, record, _ = checkout
    file = root / "record.json"
    file.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    return subprocess.run([sys.executable, str(SCRIPT), command, str(file), "--root", str(root), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8")


@pytest.mark.parametrize("visual", [None, False])
def test_visualization_off_creates_no_file(checkout, visual):
    root, record, git = checkout
    if visual is not None:
        record["visual"] = visual
    head = git("rev-parse", "HEAD")
    checked = run(checkout, "check")
    assert checked.returncode == 0, checked.stderr
    assert json.loads(checked.stdout) == {"task": record["task"], "mode": "design", "state": "waiting",
                                          "visual": False, "head": head, "evidence": 0}
    output = root / "preview.html"
    result = run(checkout, "visualize", "--output", output)
    assert result.returncode == 1 and not output.exists()
    assert git("rev-parse", "HEAD") == head
    assert git("branch", "--show-current") == record["git"]["branch"]


@pytest.mark.parametrize(("mode", "fields", "heading"), [
    ("design", ("options", "prototype", "decision"), "原型与首轮系统设计"),
    ("demo", ("walkthrough", "environment", "limitations"), "Demo 展示"),
    ("implement", ("change", "acceptance", "rollout"), "功能实现与更新"),
    ("refactor", ("invariants", "parity", "rollback"), "重构"),
])
def test_all_modes_can_opt_in_and_render_safely(checkout, mode, fields, heading):
    root, record, _ = checkout
    record.update(mode=mode, details={key: "<script>test&value</script>" for key in fields}, visual=True)
    output = root / "preview.html"
    run_result = run(checkout, "visualize", "--output", output)
    assert run_result.returncode == 0, run_result.stderr
    before = output.read_bytes()
    html = before.decode("utf-8")
    assert heading in html and "&lt;script&gt;test&amp;value&lt;/script&gt;" in html
    assert "<script>" not in html and record["git"]["base"] in html
    assert run(checkout, "visualize", "--output", output).returncode == 2
    assert output.read_bytes() == before


def test_ready_design_needs_evidence_and_decision_reference(checkout):
    _, record, _ = checkout
    record["state"] = "ready"
    out = run(checkout, "check")
    assert out.returncode == 2 and "evidence reference" in out.stderr
    record["evidence"] = ["docs/prototype-test.md"]
    out = run(checkout, "check")
    assert out.returncode == 2 and "decision reference" in out.stderr
    record["decision_ref"] = "docs/adr/0001-boundaries.md"
    assert run(checkout, "check").returncode == 0


def test_mode_information_and_visual_opt_in_are_not_coerced(checkout):
    _, record, _ = checkout
    record["mode"] = "refactor"  # design fields from example are not refactor evidence.
    assert run(checkout, "check").returncode == 2
    record["mode"] = "design"
    record["visual"] = "true"
    result = run(checkout, "check")
    assert result.returncode == 2 and "expected boolean" in result.stderr


def test_branch_and_baseline_must_match_actual_checkout(checkout):
    _, record, git = checkout
    record["git"]["branch"] = "task/unrelated"
    result = run(checkout, "check")
    assert result.returncode == 2 and "checkout does not match" in result.stderr
    record["git"]["branch"] = "task/notification-settings"
    record["git"]["base"] = git("commit-tree", "HEAD^{tree}", "-m", "unrelated history")
    result = run(checkout, "check")
    assert result.returncode == 2 and "not an ancestor" in result.stderr
