"""Verify actual scenario guide distribution through setup, init/add, and update."""
import os
from pathlib import Path
import re
import sys

import pytest

from test_codegraph_manifest import MANIFEST, cli, ok, repo, run, snapshot
from vibe_tool.discovery import resolve_manifest
from vibe_tool.portable import render

GUIDES = Path("references/scenarios")
INDEX = GUIDES / "INDEX.md"
LEGACY = pytest.mark.skipif(os.name == "nt", reason="Legacy install uses Bash")
MANIFEST_INFO = resolve_manifest(MANIFEST.parent, "vibe-coding")


def check_guides(project, selected):
    index = project / INDEX
    links = re.findall(r"\]\(([^)]+)\)", index.read_text(encoding="utf-8"))
    assert links == [f"{name}.md" for name in selected]
    for name in selected:
        assert (index.parent / f"{name}.md").read_bytes() == (
            MANIFEST / "scenarios" / name / "CLAUDE.md"
        ).read_bytes()


@pytest.mark.parametrize("scenario", ["", *MANIFEST_INFO.scenarios])
def test_portable_publishes_only_the_selected_guides(tmp_path, scenario):
    render(MANIFEST_INFO, tmp_path / "out", tmp_path / "project",
           {"provider": "git", "scenario": scenario})
    out = tmp_path / "out"
    selected = [scenario] if scenario else []
    check_guides(out, selected)
    assert {p.stem for p in (out / GUIDES).glob("*.md")} == {"INDEX", *selected}
    rules_index = out / "rules/vibe-coding/INDEX.md"
    link = re.search(r"\[Selected scenario guides\]\(([^)]+)\)", rules_index.read_text())
    assert link is not None
    assert (rules_index.parent / link[1]).resolve() == (out / INDEX).resolve()


def test_generic_setup_with_two_guides_preserves_project_instructions(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_PROJECTS_FILE", str(tmp_path / "registry.json"))
    target = tmp_path / "existing project"
    target.mkdir()
    instruction = target / "AGENTS.md"
    instruction.write_text("# Existing project instructions\n", encoding="utf-8")
    args = ("setup", "vibe-coding", target, "--harness", "generic", "--provider=git",
            "--scenario=fullstack-web,saas")
    before = snapshot(target)
    ok(cli(repo, *args, "--dry-run"))
    assert snapshot(target) == before
    ok(cli(repo, *args))
    check_guides(target, ["fullstack-web", "saas"])
    original, separator, managed = instruction.read_text(encoding="utf-8").partition(
        "\n<!-- vibe:setup:vibe-coding:begin -->\n"
    )
    assert original == "# Existing project instructions\n" and separator
    assert "[portable rule scope](rules/vibe-coding/INDEX.md)" in managed
    script = target / "rules/vibe-coding/commands/agent-eval/eval_report.py"
    inputs = tmp_path / "result.json"
    inputs.write_text("{}", encoding="utf-8")
    assert run([sys.executable, script, inputs, tmp_path / "report.md"], cwd=target).returncode == 1
    ok(cli(repo, *args, "--check"))


@LEGACY
def test_legacy_add_preserves_existing_instruction_and_local_guide(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_PROJECTS_FILE", str(tmp_path / "registry.json"))
    target = tmp_path / "existing project"
    (target / GUIDES).mkdir(parents=True)
    for p, data in [
        (target / "CLAUDE.md", b"Own instructions\n"),
        (target / GUIDES / "frontend.md", b"Own frontend guide\n"),
    ]:
        p.write_bytes(data)
    args = ("add", "manifest", "vibe-coding", target, "--provider=git",
            "--scenario=frontend,api-service")
    before = snapshot(target)
    result = cli(repo, *args, "--dry-run")
    ok(result)
    assert "WILL  references/scenarios/api-service.md" in result.stdout
    assert snapshot(target) == before
    ok(cli(repo, *args))
    assert (target / "CLAUDE.md").read_bytes() == b"Own instructions\n"
    assert (target / GUIDES / "frontend.md").read_bytes() == b"Own frontend guide\n"
    assert (target / GUIDES / "api-service.md").read_bytes() == (
        MANIFEST / "scenarios/api-service/CLAUDE.md"
    ).read_bytes()
    assert "(frontend.md)" in (target / INDEX).read_text(encoding="utf-8")
    assert "(api-service.md)" in (target / INDEX).read_text(encoding="utf-8")


@LEGACY
def test_legacy_update_refreshes_index_and_can_undo_guide_writes(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("VIBE_PROJECTS_FILE", str(tmp_path / "registry.json"))
    target = tmp_path / "project"
    ok(cli(repo, "init", "vibe-coding", target, "--provider=git", "--scenario=frontend"))
    check_guides(target, ["frontend"])
    # Simulate an earlier install whose selected guide hasn't been shipped yet.
    (target / GUIDES / "frontend.md").unlink()
    (target / INDEX).unlink()
    before = snapshot(target)
    update = ("update", "manifest", "vibe-coding", target)
    ok(cli(repo, *update, "--dry-run"))
    assert snapshot(target) == before
    ok(cli(repo, *update))
    check_guides(target, ["frontend"])
    [restore] = list((target / ".vibe-tool/backups").glob("*/restore.py"))
    ok(run([sys.executable, "-I", "-B", restore], cwd=target))
    assert not (target / INDEX).exists()
    assert not (target / GUIDES / "frontend.md").exists()
    ok(cli(repo, *update, "--scenario=cli-tool"))
    check_guides(target, ["cli-tool"])
