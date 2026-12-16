"""Exercise collaboration routing in temporary projects, without hosted services."""
import json
import os
import re
import sys

import pytest

from test_codegraph_manifest import MANIFEST, cli, ok, repo, run, snapshot

SCRIPT = "scripts/collaboration_route.py"
GUIDE = "references/collaboration-modes.md"
SOURCE = "references/collaboration-modes-workflow.json"
SVG = "references/collaboration-modes-workflow.svg"
ASSETS = (SCRIPT, GUIDE, SOURCE, SVG, "scripts/task_handoff.py", "references/task-handoff.md",
          "references/task-handoff-workflow.json", "references/task-handoff-workflow.svg",
          "scripts/parallel_check.py", "references/parallel-check.md",
          "references/parallel-check-workflow.json", "references/parallel-check-workflow.svg",
          "scripts/collaboration_data.py", "scripts/forge_issues.py", "scripts/task_sync.py",
          "references/task-sync.md", "references/task-sync-workflow.json", "references/task-sync-workflow.svg",
          "scripts/integration_git.py", "scripts/integration_check.py", "references/integration.md",
          "references/integration-workflow.json", "references/integration-workflow.svg")
LEGACY = pytest.mark.skipif(os.name == "nt", reason="Legacy install uses Bash")


def preview(root, *args):
    result = run([sys.executable, "-B", root / SCRIPT, *args], cwd=root)
    ok(result)
    return json.loads(result.stdout)


def check_install(root, contract):
    text = (root / contract).read_text(encoding="utf-8")
    for asset in ASSETS:
        assert (root / asset).is_file()
        if not asset.startswith("scripts/"):
            assert f"]({asset})" in text
    for link in re.findall(r"\]\(([^)#]+)\)", (root / GUIDE).read_text(encoding="utf-8")):
        assert (root / GUIDE).with_name(link).is_file()
    before = snapshot(root)
    ok(run([sys.executable, "-B", "scripts/render_codegraph_workflow.py",
            "--source", SOURCE, "--output", SVG, "--check"], cwd=root))
    ok(run([sys.executable, "-B", "scripts/render_codegraph_workflow.py",
            "--source", "references/task-handoff-workflow.json",
            "--output", "references/task-handoff-workflow.svg", "--check"], cwd=root))
    ok(run([sys.executable, "-B", "scripts/render_codegraph_workflow.py",
            "--source", "references/parallel-check-workflow.json",
            "--output", "references/parallel-check-workflow.svg", "--check"], cwd=root))
    plan = run([sys.executable, "scripts/parallel_check.py", "references/parallel-check.example.json"], cwd=root)
    ok(plan)
    assert json.loads(plan.stdout)["next_batch"] == ["N-21", "N-22", "N-26"]
    for name in ("task-sync", "integration"):
        ok(run([sys.executable, "-B", "scripts/render_codegraph_workflow.py", "--check",
                "--source", f"references/{name}-workflow.json",
                "--output", f"references/{name}-workflow.svg"], cwd=root))
    sync = run([sys.executable, "scripts/task_sync.py", "summary", "references/task-summary.example.json"], cwd=root)
    assert sync.returncode == 1 and not json.loads(sync.stdout)["network_performed"]
    gate = run([sys.executable, "scripts/integration_check.py", "references/integration.example.json"], cwd=root)
    ok(gate)
    assert json.loads(gate.stdout)["status"] == "waiting"
    assert preview(root) == {"mode": "solo", "source": "project", "next": "existing-workflow"}
    for option in ("--project-mode", "--task-mode"):
        conflict = run([sys.executable, SCRIPT, option, "team"], cwd=root)
        assert conflict.returncode == 2 and "overrides are disabled" in conflict.stderr
    for relative in ("scripts/collaboration_mode.py", "scripts/task_context.py", "references/task-context.md"):
        assert (root / relative).is_file()
    ok(run([sys.executable, "scripts/render_codegraph_workflow.py", "--check",
            "--source", "references/task-context-workflow.json",
            "--output", "references/task-context-workflow.svg"], cwd=root))
    assert snapshot(root) == before


@pytest.mark.parametrize("operation", [pytest.param("init", marks=LEGACY),
                                       pytest.param("add", marks=LEGACY), "setup"])
def test_install(repo, tmp_path, operation):
    project = tmp_path / "new project"
    args = [operation, "vibe-coding", project, "--provider=git"]
    if operation == "add":
        project.mkdir()
        args.insert(1, "manifest")
    if operation == "setup":
        args.append("--harness=generic")
    ok(cli(repo, *args))
    check_install(project, "VIBE.md")
    if operation == "setup":
        check_install(project / "rules/vibe-coding", "CONTRACT.md")


@LEGACY
def test_update_and_restore_leave_project_decisions_alone(repo, tmp_path):
    project = tmp_path / "existing project"
    ok(cli(repo, "init", "vibe-coding", project, "--provider=git"))
    for asset in ASSETS:
        (project / asset).unlink()
    (project / "VIBE.md").write_text("# Earlier manifest\n")
    agreement = project / "TEAM.md"
    agreement.write_text("Team: product decisions belong to the product lead.\n")
    before = snapshot(project)
    args = "update", "manifest", "vibe-coding", project
    ok(cli(repo, *args, "--dry-run"))
    assert snapshot(project) == before
    ok(cli(repo, *args))
    check_install(project, "VIBE.md")
    assert snapshot(project)["TEAM.md"] == before["TEAM.md"]
    restore, = (project / ".vibe-tool/backups").glob("*/restore.py")
    ok(run([sys.executable, "-I", "-B", restore], cwd=project))
    assert snapshot(project) == before


@pytest.mark.parametrize("operation,mode", [
    pytest.param("init", "team", marks=LEGACY),
    pytest.param("add", "cross-team", marks=LEGACY),
    ("setup", "team"), ("setup", "cross-team"), ("setup", "solo"),
])
def test_initial_choice_is_stable(repo, tmp_path, operation, mode):
    target = tmp_path / "chosen"
    target.mkdir()
    args = [operation, "vibe-coding", target, "--provider=git"]
    if operation == "add":
        args.insert(1, "manifest")
    if operation == "setup":
        args.append("--harness=generic")
    ok(cli(repo, *args, "--collaboration", mode, "--dry-run"))
    assert not snapshot(target)
    ok(cli(repo, *args, "--collaboration=" + mode))
    setting = target / "VIBE_COLLABORATION"
    assert setting.read_text().strip() == mode
    assert preview(target)["next"] == {"team": "check-responsibilities", "cross-team": "check-shared-contract",
                                      "solo": "existing-workflow"}[mode]
    if operation == "setup":
        assert preview(target / "rules/vibe-coding")["mode"] == mode
    before = snapshot(target)
    other = "team" if mode == "solo" else "solo"
    conflict = cli(repo, *args, "--collaboration", other, *([] if operation == "setup" else ["--force"]))
    assert conflict.returncode and "already" in conflict.stderr
    assert snapshot(target) == before
    ok(cli(repo, *args))
    if operation == "setup":
        ok(cli(repo, "setup", "vibe-coding", target, "--check"))
        ok(cli(repo, "setup", "vibe-coding", target, "--check", "--collaboration", mode))
        assert cli(repo, "setup", "vibe-coding", target, "--check", "--collaboration", other).returncode
        ok(cli(repo, "project", "update", "chosen", "--manifest", "vibe-coding"))
        ok(cli(repo, "setup", "vibe-coding", target, "--check"))
    else:
        ok(cli(repo, "update", "manifest", "vibe-coding", target))
    assert setting.read_text().strip() == mode
    assert preview(target)["mode"] == mode


def test_legacy_uses_solo_and_rejects_inferred_overrides():
    assert preview(MANIFEST)["mode"] == "solo"
    result = run([sys.executable, SCRIPT, "--task-mode", "team"], cwd=MANIFEST)
    assert result.returncode == 2 and not result.stdout


def test_invalid_or_ambiguous_install_never_selects_a_mode(repo, tmp_path):
    target = tmp_path / "bad-mode"
    for args in (["--collaboration=teams"], ["--collaboration=team", "--collaboration=solo"]):
        assert cli(repo, "setup", "vibe-coding", target, *args).returncode
        assert not target.exists()
    target.mkdir()
    (target / "VIBE_COLLABORATION").write_text("solo\nteam\n")
    before = snapshot(target)
    assert cli(repo, "setup", "vibe-coding", target).returncode
    assert snapshot(target) == before

def test_decision_is_not_assigned_to_operator_by_default(tmp_path):
    question = "--decision", "business"
    assert preview(MANIFEST, *question)["next"] == "existing-workflow"
    (tmp_path / "scripts").mkdir()
    for name in (SCRIPT, "scripts/collaboration_mode.py"):
        (tmp_path / name).write_bytes((MANIFEST / name).read_bytes())
    (tmp_path / "VIBE_COLLABORATION").write_text("team")
    result = preview(tmp_path, *question, "--owner", "product")
    assert (result["next"], result["role"], result["owner"]) == ("ask-owner", "product-owner", "product")
    for candidates in [(), ("--owner", "one", "--owner", "two")]:
        assert preview(tmp_path, *question, *candidates)["next"] == "clarify-owner"


@pytest.mark.parametrize("bad", [
    ("--task-mode", "teams"), ("--project-mode", "bad", "--task-mode", "solo"),
    ("--task-mode", "team", "--task-mode", "solo"), ("--require", "reviewer"),
    ("--owner", "person"), ("--decision", "review", "--owner", "  "),
])
def test_invalid_inputs_do_not_select_solo(bad):
    result = run([sys.executable, SCRIPT, *bad], cwd=MANIFEST)
    assert result.returncode == 2 and not result.stdout


@pytest.mark.parametrize("mode", ["cross-team", "solo"])
def test_changed_revision_or_mode_preserves_required_parties(mode, tmp_path):
    (tmp_path / "scripts").mkdir()
    for name in (SCRIPT, "scripts/collaboration_mode.py"):
        (tmp_path / name).write_bytes((MANIFEST / name).read_bytes())
    (tmp_path / "VIBE_COLLABORATION").write_text(mode)
    args = ("--project-mode", mode, "--revision", "v2",
            "--require", "provider", "--require", "consumer", "--seen", "provider", "v2")
    for seen in [(), ("--seen", "consumer", "v1")]:
        result = preview(tmp_path, *args, *seen)
        assert result["next"] == "wait-for-evidence" and result["missing"] == ["consumer"]
    assert preview(tmp_path, *args, "--seen", "consumer", "v2")["next"] == "verify-evidence"


def test_recovery_and_rework_do_not_ask_for_business_decisions():
    args = ("--event",)
    assert preview(MANIFEST, *args, "cancel")["next"] == "check-recovery"
    failure = preview(MANIFEST, *args, "failure")
    assert failure["next"] == "return-to-executor" and failure["recheck"] == "integration"


@pytest.mark.parametrize("command", ["setup", "project"])
def test_refresh_keeps_edited_readme_and_updates_managed_instructions(repo, tmp_path, command):
    project = tmp_path / "existing"
    setup = ("setup", "vibe-coding", project, "--harness=generic")
    ok(cli(repo, *setup, "--provider=git"))
    readme = project / "README.md"
    readme.write_text("Project notes after initialization\n")
    template = repo / "manifests/vibe-coding/VIBE.md"
    template.write_text(template.read_text() + "\nUpdated integration guidance.\n")
    previous = snapshot(project)
    update = setup if command == "setup" else ("project", "update", "existing", "--manifest", "vibe-coding")
    ok(cli(repo, *update, "--dry-run"))
    assert snapshot(project) == previous
    ok(cli(repo, *update))
    assert "Updated integration guidance." in (project / "VIBE.md").read_text()
    assert readme.read_text() == "Project notes after initialization\n"
    ok(cli(repo, "setup", "vibe-coding", project, "--check", "--provider=git", "--collaboration=solo"))
    readme.write_text("More project notes\n")
    ok(cli(repo, "setup", "vibe-coding", project, "--check"))


def test_refresh_rejects_edited_managed_contract_before_any_writes(repo, tmp_path):
    project = tmp_path / "edited"
    setup = ("setup", "vibe-coding", project, "--harness=generic")
    ok(cli(repo, *setup))
    (project / "VIBE.md").write_text("My own project rules\n")
    (repo / "manifests/vibe-coding/references/task-sync.md").write_text("A new guide.\n")
    before = snapshot(project)
    result = cli(repo, *setup)
    assert result.returncode and "VIBE.md" in result.stdout + result.stderr
    assert snapshot(project) == before
