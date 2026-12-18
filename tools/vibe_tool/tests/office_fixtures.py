"""Offline dependency layouts for the Office + writing integration tests."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[3]
CORE = {'office', 'office-quality', 'z-writing', 'omnidraw', 'omnisheet', 'omnippt',
        *(f'anthropics/skills/{fmt}' for fmt in ('docx', 'xlsx', 'pptx', 'pdf'))}
DECKS = {f'bluewhite-ppt-skills/{name}' for name in (
    'research-ppt-skill', 'dachuang-ppt', 'bluewhite-paper-review-deck', 'blue-report-ppt')}


def install_writing_sources(repo):
    # Use the actual first-party bundles so installation exercises their nested
    # reference paths and VIBE.md. Only the external engines are stubs.
    for name in ('z-writing', 'z-humanizer'):
        shutil.copytree(ROOT / 'mine' / name, repo / 'mine' / name, symlinks=True,
                        ignore=shutil.ignore_patterns('__pycache__'))
    for name in ('ai-vibe-writing', 'unslop', 'academic-humanizer', 'humanizer-zh-academic', *DECKS):
        path = repo / 'skills' / name
        path.mkdir(parents=True)
        (path / 'SKILL.md').write_text(f'---\nname: {path.name}\ndescription: fixture\n---\n')
