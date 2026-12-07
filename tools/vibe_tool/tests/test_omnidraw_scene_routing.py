"""Executable scene routing honors distinct user requirements and missing evidence."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / 'mine/omnidraw/scripts/route_scene.py'


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding='utf-8')


@pytest.mark.parametrize(('part', 'extra', 'tool'), [
    ('data', [], 'matplotlib'),
    ('data', ['--interactive'], 'scientific-visualization (Plotly)'),
    ('architecture', [], 'mermaid'),
    ('architecture', ['--scientific'], 'ccf-visual-composer'),
    ('relationship', [], 'mermaid'),
    ('uml', [], 'plantuml'),
    ('dashboard', [], 'creating-dashboards'),
    ('network', [], 'networkx'),
    ('map', [], 'geopandas'),
    ('illustration', [], 'available-image-generation'),
    ('patent', [], 'chinese-patent-drawer'),
    ('existing-panel', [], 'matplotlib (panel reconstruction)'),
    ('table', [], 'omnisheet'),
])
def test_route_part_is_a_candidate_not_a_claim_of_availability(part, extra, tool):
    p = run('--part', part, '--format', 'svg', '--data', 'ready', *extra)
    assert p.returncode == 0, p.stderr
    result = json.loads(p.stdout)
    assert result['parts'][0]['tool_candidate'] == tool
    assert result['availability'] == 'not-checked'
    assert result['reference_status'] == 'not-searched-or-inspected'


def test_mixed_paper_and_user_reference_keep_separate_routes():
    p = run('--part', 'scientific', '--part', 'data', '--data', 'ready', '--format', 'editable pptx',
            '--user-reference', '--editable', '--topic', 'robot navigation')
    assert p.returncode == 0, p.stderr
    result = json.loads(p.stdout)
    assert [x['tool_candidate'] for x in result['parts']] == ['ccf-visual-composer', 'matplotlib']
    assert result['reference_handling'] == 'inspect-user-reference-first'
    assert result['format'] == 'editable pptx' and result['editable'] is True


def test_missing_data_does_not_invent_evidence():
    p = run('--part', 'data', '--part', 'scientific', '--data', 'missing', '--format', 'pdf')
    assert p.returncode == 1
    rows = json.loads(p.stdout)['parts']
    assert rows[0]['action'] == 'request-data'
    assert rows[1]['action'] == 'check-capability-and-produce'


def test_explicit_tool_is_preserved_even_if_it_requires_capability_check():
    p = run('--part', 'architecture', '--data', 'not-needed', '--format', 'vsdx', '--explicit-tool', 'requested-editor')
    result = json.loads(p.stdout)
    assert p.returncode == 0 and result['parts'][0]['tool_candidate'] == 'requested-editor'
    assert result['format'] == 'vsdx' and result['availability'] == 'not-checked'


def test_data_never_silently_marked_unnecessary():
    p = run('--part', 'map', '--data', 'not-needed', '--format', 'png')
    assert p.returncode == 2 and not p.stdout


def test_installed_skill_routes_without_source_checkout(tmp_path):
    import shutil
    from vibe_tool.skill import add_skill

    repo = tmp_path / 'source'
    (repo / 'manifests').mkdir(parents=True)
    (repo / 'skills').mkdir()
    shutil.copytree(ROOT / 'mine/omnidraw', repo / 'mine/omnidraw',
                    ignore=shutil.ignore_patterns('__pycache__', 'node_modules', '.git'))
    project = tmp_path / 'project'
    assert add_skill((repo / 'skills', repo / 'mine'), 'omnidraw', project) == 0
    skill = project / '.agents/skills/omnidraw'
    shutil.rmtree(repo)
    command = [sys.executable, str(skill / 'scripts/route_scene.py'), '--part', 'scientific',
               '--part', 'data', '--data', 'ready', '--format', 'SVG and source', '--user-reference']
    p = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', cwd=project)
    assert p.returncode == 0, p.stderr
    output = json.loads(p.stdout)
    assert [p['tool_candidate'] for p in output['parts']] == ['ccf-visual-composer', 'matplotlib']
    assert output['reference_handling'] == 'inspect-user-reference-first'
    assert (skill / 'references/visualization-scenarios.md').is_file()
    assert (skill / 'references/visualization-scenarios_EN.md').is_file()
    assert (skill / 'references/grant-figures.md').is_file()
    structure = subprocess.run([sys.executable, str(skill / 'scripts/route_scene.py'),
                                '--part', 'structure', '--structure-kind', 'research',
                                '--content', 'ready', '--data', 'not-needed', '--format', 'svg'],
                               capture_output=True, text=True, encoding='utf-8', cwd=project)
    assert structure.returncode == 0, structure.stderr
    assert json.loads(structure.stdout)['parts'][0]['structure_kind'] == 'research'
    assert (skill / 'VERSION').read_text().strip() == '0.2.0'
