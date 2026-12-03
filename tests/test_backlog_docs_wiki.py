"""Black-box checks for the document inventory and wiki evidence handoff."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as et

import pytest


REPO = Path(__file__).resolve().parents[1]
VIBE = REPO / "manifests/vibe-coding"
RESEARCH = REPO / "manifests/auto-research"
DATE = "2026-12-02"
WIKI_EXAMPLE = "templates/RESEARCH_WIKI_LEDGER.json.example"
FIXTURE = "templates/RESEARCH_WIKI_EVIDENCE.txt.example"


def run(script, *args, cwd):
    return subprocess.run(
        [sys.executable, str(script), *map(str, args)], cwd=cwd, text=True, encoding="utf-8",
        capture_output=True, check=False,
    )


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root, rows, as_of=DATE):
    (root / "inventory.json").write_text(json.dumps({"schema_version": 1, "documents": rows}), encoding="utf-8")
    return run(VIBE / "scripts/docs_lifecycle.py", "--inventory", "inventory.json", "--as-of", as_of, "--json", cwd=root)


def active():
    return {
        "id": "current", "path": "now.md", "owner": "docs-owner", "route": "vibe-coding",
        "status": "active", "last_reviewed": "2026-11-01", "review_by": DATE,
    }


def archived(root):
    return {
        "id": "old", "path": "old.md", "owner": "docs-owner", "route": "office",
        "status": "superseded", "replaced_by": "current", "retired_on": "2026-10-25",
        "reason": "A new guide supersedes this procedure", "sha256": digest(root / "old.md"),
    }


def test_inventory_checks_archive_and_sources_without_writing(tmp_path):
    (tmp_path / "now.md").write_bytes(b"Current.\n")
    old = tmp_path / "old.md"
    old.write_bytes(b"Historical.\n")
    source = tmp_path / "help.txt"
    source.write_bytes(b"Actual command help.\n")
    doc = dict(active(), reviewed_sources={"help.txt": digest(source)})
    historical = archived(tmp_path)
    initial = inventory(tmp_path, [doc, historical])
    assert initial.returncode == 0, initial.stderr
    assert json.loads(initial.stdout)["documents"][1]["current"] == "current"
    source.write_bytes(b"Changed command help.\n")
    old.write_bytes(b"Accidental change to archive.\n")
    result = inventory(tmp_path, [doc, historical], "2026-12-03")
    assert result.returncode == 1
    rows = json.loads(result.stdout)["documents"]
    assert "review overdue" in rows[0]["issues"][0]
    assert "reviewed source changed: help.txt" in rows[0]["issues"]
    assert "archived document bytes changed" in rows[1]["issues"]
    assert source.read_bytes() == b"Changed command help.\n"
    assert old.read_bytes() == b"Accidental change to archive.\n"


def test_inventory_rejects_cycles_missing_owner_and_escaping_paths(tmp_path):
    (tmp_path / "old.md").write_bytes(b"Historical.\n")
    row = dict(archived(tmp_path), replaced_by="old", owner=" ")
    result = inventory(tmp_path, [dict(active(), path="../elsewhere.md"), row])
    assert result.returncode == 1
    assert "project-relative file path" in result.stdout
    assert "owner is required" in result.stdout
    assert "replacement cycle at old" in result.stdout
    assert inventory(tmp_path, [row], "yesterday").returncode == 2


def test_inventory_relative_linkage_does_not_accept_symlinks(tmp_path):
    (tmp_path / "elsewhere.md").write_bytes(b"Outside logical path.\n")
    try:
        (tmp_path / "now.md").symlink_to(tmp_path / "elsewhere.md")
    except (OSError, NotImplementedError):
        pytest.skip("symbolic links unavailable")
    result = inventory(tmp_path, [active()])
    assert result.returncode == 1
    assert "symlink is not a stable source" in result.stdout


def wiki(root, *args, **kwargs):
    return run(RESEARCH / "scripts/research_wiki.py", *args, cwd=root, **kwargs)


def make_wiki(tmp_path):
    fixture = tmp_path / FIXTURE
    fixture.parent.mkdir()
    fixture.write_bytes((RESEARCH / FIXTURE).read_bytes())
    ledger = tmp_path / "refine-logs/contracts/CLAIM_EVIDENCE.json"
    ledger.parent.mkdir(parents=True)
    contract = json.loads((RESEARCH / WIKI_EXAMPLE).read_text(encoding="utf-8"))
    contract["existing_analysis_fields"] = ["retained"]
    ledger.write_text(json.dumps(contract), encoding="utf-8")
    return fixture, ledger, contract


def test_wiki_query_preserves_negative_results_and_does_not_modify_inputs(tmp_path):
    fixture, ledger, contract = make_wiki(tmp_path)
    result = wiki(tmp_path, "query", "--relation", "contradicts", "retry", "batch")
    assert result.returncode == 0, result.stderr
    claim = json.loads(result.stdout)["claims"][0]
    assert claim["id"] == "batch-latency"
    assert claim["experiment_relations"] == ["contradicts", "supports"]
    assert claim["proof_status"] == "not-applicable"
    assert claim["citations"][1]["lines"] == [3, 3]
    assert claim["citations"][1]["sha256"] == digest(fixture)
    assert json.loads(ledger.read_text(encoding="utf-8")) == contract
    assert json.loads(wiki(tmp_path, "query", "not-present").stdout) == {"claims": []}


@pytest.mark.parametrize("field,value,error", [
    ("lines", [3, 4], "invalid source line range"),
    ("path", "../escape.txt", "project-relative source file"),
    ("sha256", "0" * 64, "source SHA-256 mismatch"),
    ("kind", "proof", "proof relation must be proof or counterexample"),
])
def test_wiki_invalid_evidence_is_never_returned(tmp_path, field, value, error):
    _, ledger, data = make_wiki(tmp_path)
    data["wiki_index"]["claims"][0]["evidence"][0][field] = value
    ledger.write_text(json.dumps(data), encoding="utf-8")
    result = wiki(tmp_path, "query", "batch")
    assert result.returncode == 1
    assert error in result.stderr
    assert not result.stdout


def test_wiki_does_not_infer_proof_from_an_experiment(tmp_path):
    _, ledger, data = make_wiki(tmp_path)
    data["wiki_index"]["claims"][0]["proof_status"] = "proof-checked"
    ledger.write_text(json.dumps(data), encoding="utf-8")
    result = wiki(tmp_path, "check")
    assert result.returncode == 1
    assert "requires a separate proof source" in result.stderr


def test_wiki_can_query_work_not_yet_tested(tmp_path):
    _, ledger, data = make_wiki(tmp_path)
    data["wiki_index"]["claims"][0]["evidence"] = []
    ledger.write_text(json.dumps(data), encoding="utf-8")
    result = wiki(tmp_path, "query", "--relation", "not-tested")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["claims"][0]["citations"] == []


@pytest.mark.parametrize("base, renderer, workflow", [
    (VIBE, "render_codegraph_workflow.py", "docs-lifecycle-workflow"),
    (RESEARCH, "render_idea_workflow.py", "research-wiki-workflow"),
])
def test_diagrams_regenerate_and_drift_detection_is_read_only(base, renderer, workflow, tmp_path):
    script = base / "scripts" / renderer
    source = base / "references" / f"{workflow}.json"
    expected = base / "references" / f"{workflow}.svg"
    actual = tmp_path / "workflow.svg"
    render = run(script, "--source", source, "--output", actual, cwd=base)
    assert render.returncode == 0, render.stderr
    assert actual.read_bytes() == expected.read_bytes()
    et.parse(actual)
    actual.write_bytes(b"<svg/>")
    check = run(script, "--source", source, "--output", actual, "--check", cwd=base)
    assert check.returncode != 0
    assert actual.read_bytes() == b"<svg/>"


@pytest.mark.skipif(os.name == "nt" or not shutil.which("bash"), reason="legacy initializer uses bash")
def test_research_shell_install_preserves_existing_claim_contract(tmp_path):
    original = tmp_path / "refine-logs/contracts/CLAIM_EVIDENCE.json"
    original.parent.mkdir(parents=True)
    original.write_bytes(b'{"existing":true}\n')
    native = subprocess.run(["bash", str(RESEARCH / "scripts/init-auto-research.sh"), str(tmp_path)],
                            text=True, capture_output=True, check=False)
    assert native.returncode == 0, native.stderr
    assert original.read_bytes() == b'{"existing":true}\n'
    example = run(tmp_path / "scripts/research_wiki.py", "--ledger", WIKI_EXAMPLE, "check", cwd=tmp_path)
    assert example.returncode == 0, example.stderr
    assert "1 claim," in example.stdout
    check = run(tmp_path / "scripts/render_idea_workflow.py", "--source", "references/research-wiki-workflow.json",
                "--output", "references/research-wiki-workflow.svg", "--check", cwd=tmp_path)
    assert check.returncode == 0, check.stderr
