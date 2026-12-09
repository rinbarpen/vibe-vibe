"""Roadmap tools travel with the manifest; project roadmaps do not."""

from pathlib import Path
import sys

import pytest

from test_codegraph_manifest import MANIFEST, cli, ok, repo, run, snapshot


GUIDE = "references/roadmap.md"
SOURCE = "references/roadmap-workflow.json"
DIAGRAM = "references/roadmap-workflow.svg"
TEMPLATE = "templates/ROADMAP.md.example"
INIT = "scripts/init_roadmap.py"
BOARD = "scripts/render_roadmap.py"
DEMO = "templates/roadmap-demo.md"
PREVIEW = "references/roadmap-demo.html"
ASSETS = GUIDE, SOURCE, DIAGRAM, TEMPLATE, INIT, BOARD, DEMO, PREVIEW


def initialize(root, *args):
    return run([sys.executable, "-B", root / INIT, *args], cwd=root)


def render(root, *args, output=DIAGRAM):
    return run([sys.executable, "-B", root / "scripts/render_codegraph_workflow.py",
                "--source", SOURCE, "--output", output, *args], cwd=root)


def board(root, source, output):
    return run([sys.executable, "-B", root / BOARD, source, "--output", output], cwd=root)


@pytest.mark.parametrize("operation", ["init", "add", "setup"])
def test_roadmap_is_opt_in_in_each_install_layout(repo, tmp_path, operation):
    target = tmp_path / "project with spaces"
    args = [operation, "vibe-coding", target, "--provider=git"]
    if operation == "add":
        target.mkdir()
        args.insert(1, "manifest")
    if operation == "setup":
        args.append("--harness=generic")
    before = snapshot(target)
    ok(cli(repo, *args, "--dry-run"))
    assert snapshot(target) == before
    ok(cli(repo, *args))
    for relative in ASSETS:
        assert (target / relative).read_bytes() == (MANIFEST / relative).read_bytes()
    roadmap = target / "ROADMAP.md"
    assert not roadmap.exists()
    ok(render(target))
    assert (target / DIAGRAM).read_bytes() == (MANIFEST / DIAGRAM).read_bytes()
    html = target / "my board.html"
    ok(board(target, DEMO, html))
    assert html.read_bytes() == (target / PREVIEW).read_bytes()
    before = snapshot(target)
    ok(render(target, "--check"))
    assert snapshot(target) == before
    ok(initialize(target))
    assert roadmap.read_bytes() == (MANIFEST / TEMPLATE).read_bytes()
    roadmap.write_bytes(b"# Real project roadmap\n\nM1 has a custom acceptance threshold.\n")
    before = snapshot(target)["ROADMAP.md"]
    assert initialize(target).returncode == 1
    assert snapshot(target)["ROADMAP.md"] == before
    ok(cli(repo, *args, *([] if operation == "setup" else ["--force"])))
    assert snapshot(target)["ROADMAP.md"] == before


def test_seed_preserves_a_dangling_link_and_does_not_create_directories(tmp_path):
    path = tmp_path / "ROADMAP.md"
    path.symlink_to("missing.md")
    result = initialize(MANIFEST, "--root", tmp_path)
    assert result.returncode == 1, result.stderr
    assert path.readlink() == Path("missing.md")
    assert not (tmp_path / "missing.md").exists()
    absent = tmp_path / "absent"
    result = initialize(MANIFEST, "--root", absent)
    assert result.returncode == 2, result.stderr
    assert not absent.exists()


def test_drift_check_reports_missing_or_stale_svg_without_writes(tmp_path):
    output = tmp_path / "workflow.svg"
    for exists in (False, True):
        if exists:
            output.write_bytes(b"<svg/>")
        before = snapshot(tmp_path)
        result = render(MANIFEST, "--check", output=output)
        assert result.returncode == 1, result.stdout + result.stderr
        assert snapshot(tmp_path) == before


def test_board_shows_actual_milestones_and_escapes_project_content(tmp_path):
    source = tmp_path / "ROADMAP.md"
    initial = (MANIFEST / TEMPLATE).read_text(encoding="utf-8")
    rows = (
        r"| M1 | 以后 / Q2 | <script>alert(1)</script> \| delivery | 受阻 | approval | task #8 |"
        "\n| M2 | 待定 | Pending timeline | 计划中 | confirm | |"
    )
    source.write_text(initial.replace("| --- | --- | --- | --- | --- | --- |\n",
                                      "| --- | --- | --- | --- | --- | --- |\n" + rows + "\n"),
                      encoding="utf-8")
    output = tmp_path / "roadmap.html"
    ok(board(MANIFEST, source, output))
    text = output.read_text(encoding="utf-8")
    assert "<script>" not in text and "&lt;script&gt;alert(1)&lt;/script&gt; | delivery" in text
    assert text.index("以后") < text.index("以后 / Q2") < text.index("未分组") < text.index("Pending timeline")
    assert "badge blocked" in text and "task #8" in text
    before = snapshot(tmp_path)
    assert board(MANIFEST, source, output).returncode == 1
    assert snapshot(tmp_path) == before
    assert board(MANIFEST, source, source).returncode == 1
    assert snapshot(tmp_path) == before


def test_malformed_board_leaves_output_unwritten(tmp_path):
    source = tmp_path / "ROADMAP.md"
    source.write_text("# No milestone table\n")
    output = tmp_path / "roadmap.html"
    result = board(MANIFEST, source, output)
    assert result.returncode == 1 and "里程碑" in result.stderr
    assert not output.exists()


@pytest.mark.parametrize("has_roadmap", [False, True])
def test_update_and_restore_preserve_the_projects_roadmap_and_readme(repo, tmp_path, has_roadmap):
    target = tmp_path / "legacy project"
    ok(cli(repo, "init", "vibe-coding", target, "--provider=git"))
    for relative in ASSETS:
        (target / relative).unlink()
    (target / "README.md").write_bytes(b"# Product instructions\n")
    (target / "roadmap.html").write_bytes(b"<h1>Local roadmap export</h1>")
    if has_roadmap:
        (target / "ROADMAP.md").write_bytes(b"# Team roadmap\n")
    before = snapshot(target)
    ok(cli(repo, "update", "manifest", "vibe-coding", target, "--dry-run"))
    assert snapshot(target) == before
    ok(cli(repo, "update", "manifest", "vibe-coding", target))
    for relative in ASSETS:
        assert (target / relative).read_bytes() == (MANIFEST / relative).read_bytes()
    updated = snapshot(target)
    for relative in ("ROADMAP.md", "README.md", "roadmap.html"):
        assert updated.get(relative) == before.get(relative)
    restore, = (target / ".vibe-tool/backups").glob("*/restore.py")
    ok(run([sys.executable, "-I", "-B", restore], cwd=target))
    assert snapshot(target) == before
