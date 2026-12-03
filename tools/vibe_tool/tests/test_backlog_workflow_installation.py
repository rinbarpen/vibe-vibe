"""Install-time parity and update eligibility for delivery workflow resources."""
from pathlib import Path
import os
import subprocess
import sys

import pytest

from vibe_tool.discovery import resolve_manifest
from vibe_tool.manifest_update import render_manifest
from vibe_tool.portable import VIBE_WORKFLOW_ASSETS, render

ROOT = Path(__file__).resolve().parents[3]
MANIFESTS = ROOT / "manifests"


def test_portable_workflow_resources_are_byte_identical(tmp_path):
    manifest = resolve_manifest(MANIFESTS, "vibe-coding")
    stage = tmp_path / "rendered"
    render(manifest, stage, tmp_path / "target", {"provider": "git"})
    assert not (stage / ".cursor").exists()
    for asset in VIBE_WORKFLOW_ASSETS:
        assert (stage / asset).read_bytes() == (manifest.path / asset).read_bytes(), asset
    for name in ("ui-usability", "complex-systems", "docs-lifecycle", "git-collaboration", "delivery-modes", "design-mode", "demo-mode", "implement-mode", "refactor-mode"):
        result = subprocess.run([sys.executable, "scripts/render_codegraph_workflow.py",
                                 "--source", f"references/{name}-workflow.json",
                                 "--output", f"references/{name}-workflow.svg", "--check"],
                                cwd=stage, text=True, capture_output=True)
        assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.skipif(os.name == "nt", reason="The legacy update renderer needs Bash.")
def test_legacy_update_ships_workflows_but_not_project_readme(tmp_path):
    manifest = resolve_manifest(MANIFESTS, "vibe-coding")
    project = tmp_path / "current project"
    project.mkdir()
    readme = project / "README.md"
    readme.write_text("Business documentation\n")
    stage = tmp_path / "stage"
    resources = render_manifest(manifest, stage, project, {"provider": "git"})
    assert set(VIBE_WORKFLOW_ASSETS) <= {path.as_posix() for path in resources}
    assert Path("README.md") not in resources
    assert readme.read_text() == "Business documentation\n"
    for asset in VIBE_WORKFLOW_ASSETS:
        assert (stage / asset).read_bytes() == (manifest.path / asset).read_bytes(), asset


def test_research_portable_manifest_ships_wiki(tmp_path):
    manifest = resolve_manifest(MANIFESTS, "auto-research")
    stage = tmp_path / "rendered"
    render(manifest, stage, tmp_path / "target", {"provider": "git"})
    for asset in ("references/research-wiki.md", "references/research-wiki-workflow.json",
                  "references/research-wiki-workflow.svg", "scripts/research_wiki.py",
                  "templates/RESEARCH_WIKI_LEDGER.json.example"):
        assert (stage / asset).read_bytes() == (manifest.path / asset).read_bytes(), asset
