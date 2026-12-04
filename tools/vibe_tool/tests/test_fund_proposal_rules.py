"""The fund initializer publishes ordinary rules without touching legacy files."""
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[3]


def test_fund_initializer_plain_rules_and_existing_cursor_files(tmp_path):
    target = tmp_path / 'project with spaces'
    (target / '.cursor/rules').mkdir(parents=True)
    legacy = target / '.cursor/rules/custom.mdc'
    legacy.write_text('existing user rule\n')
    root_legacy = target / '.cursorrules'
    root_legacy.write_text('existing user file\n')
    run = subprocess.run(['bash', str(REPO / 'manifests/fund-proposal/scripts/vibe-init-fund.sh'), str(target)], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    rule = target / 'rules/fund-proposal/rules/fund-proposal.md'
    assert rule.is_file() and 'always: true' in rule.read_text()
    assert legacy.read_text() == 'existing user rule\n'
    assert root_legacy.read_text() == 'existing user file\n'
    assert sorted(p.name for p in legacy.parent.iterdir()) == ['custom.mdc']
    assert (target / 'rules/fund-proposal/references/workflow.svg').is_file()
    assert 'rules/fund-proposal/rules/fund-proposal.md' in (target / 'AGENTS.md').read_text()


def test_review_checklist_is_installed(tmp_path):
    target = tmp_path / "fund"
    run = subprocess.run(["bash", str(REPO / "manifests/fund-proposal/scripts/vibe-init-fund.sh"), str(target)], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout + run.stderr
    review = target / "rules/fund-proposal/references/format-review.md"
    source = REPO / "manifests/fund-proposal/references/format-review.md"
    assert review.read_bytes() == source.read_bytes()
    graph = target / "rules/fund-proposal/references"
    render = subprocess.run(["python3", str(graph / "render_workflow.py"), "--source", str(graph / "workflow.json"), "--output", str(graph / "workflow.svg"), "--check"], capture_output=True, text=True)
    assert render.returncode == 0, render.stdout + render.stderr
