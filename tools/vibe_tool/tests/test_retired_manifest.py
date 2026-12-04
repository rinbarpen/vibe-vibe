"""Retirement never silently migrates or modifies old projects."""
from pathlib import Path
import pytest
from vibe_tool.discovery import discover_manifests, resolve_manifest

ROOT = Path(__file__).resolve().parents[3]


def test_retired_manifest_is_not_discoverable_and_reports_status(tmp_path):
    manifests = ROOT / 'manifests'
    names = {m.name for m in discover_manifests(manifests)}
    assert 'auto-research' in names
    assert 'auto-research-ars' not in names
    project = tmp_path / 'existing-project'
    project.mkdir()
    artifact = project / 'research.md'
    artifact.write_text('user data', encoding='utf-8')
    with pytest.raises(ValueError, match='discontinued.*Existing project files are unchanged'):
        resolve_manifest(manifests, 'AUTO-RESEARCH-ARS')
    assert artifact.read_text(encoding='utf-8') == 'user data'
