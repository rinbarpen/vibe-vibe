"""Regression: grant figure semantics precede renderer and visual treatment."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / 'mine/omnidraw'
ROUTER = SKILL / 'scripts/route_scene.py'
FUND = ROOT / 'manifests/fund-proposal'


def route(*args):
    result = subprocess.run(
        [sys.executable, str(ROUTER), *args], capture_output=True, text=True, encoding='utf-8'
    )
    return result, json.loads(result.stdout) if result.stdout else None


def test_same_grant_context_distinguishes_research_structure_and_technical_route():
    common = ('--content', 'ready', '--data', 'not-needed', '--format', 'SVG', '--topic', '基金申请书')
    structure, s = route('--part', 'structure', '--structure-kind', 'research', *common)
    process, p = route('--part', 'process', *common)
    assert structure.returncode == process.returncode == 0
    assert s['parts'][0]['part'] == 'structure'
    assert s['parts'][0]['structure_kind'] == 'research'
    assert s['parts'][0]['tool_candidate'] == 'editable-vector (SVG or native editor)'
    assert '只为材料支持的关系使用箭头' in s['parts'][0]['checks']
    assert p['parts'][0]['part'] == 'process'
    assert p['parts'][0]['tool_candidate'] == 'mermaid'
    assert '步骤' in p['parts'][0]['checks']
    assert s['reference_status'] == p['reference_status'] == 'not-searched-or-inspected'
    assert s['availability'] == p['availability'] == 'not-checked'


@pytest.mark.parametrize('kind', ['research', 'device', 'system', 'other', 'unknown'])
def test_structure_subtype_is_declared_not_inferred(kind):
    result, data = route('--part', 'structure', '--structure-kind', kind, '--content', 'ready',
                         '--data', 'not-needed', '--format', 'editable svg')
    assert result.returncode == 0
    assert data['parts'][0]['structure_kind'] == kind
    assert '设备图核对真实空间结构' in data['parts'][0]['checks']


@pytest.mark.parametrize('part', ['structure', 'process'])
def test_missing_and_unknown_structure_content_never_count_as_ready(part):
    base = ('--part', part, '--data', 'not-needed', '--format', 'svg')
    missing, m = route(*base, '--content', 'missing')
    unknown, u = route(*base)
    assert missing.returncode == 1
    assert m['parts'][0]['action'] == 'request-content'
    assert unknown.returncode == 0
    assert u['parts'][0]['content_status'] == 'unknown'
    assert u['parts'][0]['action'] == 'check-content-and-capability'


def test_mixed_grant_panels_keep_separate_semantics_and_user_constraints():
    result, data = route('--part', 'structure', '--part', 'process', '--structure-kind', 'research',
                         '--content', 'ready', '--data', 'not-needed', '--format', 'editable pptx',
                         '--editable', '--user-reference', '--explicit-tool', 'requested-editor')
    assert result.returncode == 0
    assert [row['part'] for row in data['parts']] == ['structure', 'process']
    assert [row['tool_candidate'] for row in data['parts']] == ['requested-editor', 'requested-editor']
    assert data['reference_handling'] == 'inspect-user-reference-first'
    assert data['editable'] is True and data['format'] == 'editable pptx'


def test_structure_subtype_without_structure_is_rejected():
    result, data = route('--part', 'process', '--structure-kind', 'device', '--content', 'ready',
                         '--data', 'not-needed', '--format', 'svg')
    assert result.returncode == 2 and data is None
    assert '--structure-kind requires --part structure' in result.stderr


def test_user_facing_fund_instructions_agree_on_intent_first():
    references = [FUND / 'AGENTS.md', FUND / 'CLAUDE.md', FUND / 'README.md',
                  FUND / 'references/figure-plan.md', FUND / 'skills/fund-visuals/SKILL.md']
    for path in references:
        text = path.read_text(encoding='utf-8')
        assert '默认优先 GPT Image' not in text
        assert '研究内容结构' in text and '技术路线' in text
    guide = (SKILL / 'references/grant-figures.md').read_text(encoding='utf-8')
    for phrase in ('设备', '箭头', '参考', '真实尺寸', '字体', '可编辑'):
        assert phrase in guide
    assert 'references/grant-figures.md' in (SKILL / 'SKILL.md').read_text(encoding='utf-8')


def test_fund_body_figure_guidance_distinguishes_science_from_slide_cards():
    guide = (SKILL / 'references/grant-figures.md').read_text(encoding='utf-8')
    entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    assert '基金正文图的内容与版式' in guide
    assert '演示文稿' in guide and '研究对象' in guide and '关键问题' in guide
    assert '没有流程箭头只满足图意的一部分' in guide
    assert '不强制所有基金图都画实物、图标、机制或箭头' in guide
    assert '素材不够时将缺项标记或询问关键材料' in guide
    assert '演示文稿式标题和空泛卡片' in entry
    assert 'pmc.ncbi.nlm.nih.gov/articles/PMC8570341/figure/Fig1/' in guide
    assert '它是**机制图，不是基金结构图模板**' in guide


def test_fund_example_and_guide_are_packaged_for_installed_skill(tmp_path):
    import shutil
    from vibe_tool.skill import add_skill

    repo = tmp_path / 'source'
    (repo / 'manifests').mkdir(parents=True)
    (repo / 'skills').mkdir()
    shutil.copytree(SKILL, repo / 'mine/omnidraw',
                    ignore=shutil.ignore_patterns('__pycache__', 'node_modules', '.git'))
    project = tmp_path / 'project'
    assert add_skill((repo / 'skills', repo / 'mine'), 'omnidraw', project) == 0
    shutil.rmtree(repo)
    installed = project / '.agents/skills/omnidraw'
    guide = (installed / 'references/grant-figures.md').read_text(encoding='utf-8')
    example = installed / 'review-samples/2026-12-07-fund-structure'
    assert '基金正文图的内容与版式' in guide
    assert (example / 'figure.png').read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
    assert '位图候选稿' in (example / 'brief.md').read_text(encoding='utf-8')
    review = (example / 'review.md').read_text(encoding='utf-8')
    assert '用户反馈“这个好多了”' in review and '演示候选' in review
