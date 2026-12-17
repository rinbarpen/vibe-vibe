"""Portable setup rendering. Existing init/add and shell entrypoints stay unchanged.

Reuse native Python installers when available; otherwise mirror the explicit
resource layout of the small legacy shell installers. Never execute a shell.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

NATIVE = {
    'tutor': 'scripts/install-tutor.py',
    'office': 'scripts/install_office.py',
    'unity-game': 'scripts/install_manifest.py',
    'game-design': 'scripts/install_manifest.py',
}
LEGACY = {'vibe-coding', 'auto-research', 'ui-testing', 'fund-proposal'}

VIBE_WORKFLOW_ASSETS = (
    'references/collaboration-modes.md',
    'references/collaboration-modes-workflow.json',
    'references/collaboration-modes-workflow.svg',
    'scripts/collaboration_route.py',
    'scripts/collaboration_mode.py',
    'scripts/collaboration_data.py',
    'scripts/forge_issues.py',
    'scripts/task_sync.py',
    'references/task-sync.md',
    'references/task-summary.example.json',
    'references/task-sync-workflow.json',
    'references/task-sync-workflow.svg',
    'scripts/integration_git.py',
    'scripts/integration_check.py',
    'references/integration.md',
    'references/integration.example.json',
    'references/integration-workflow.json',
    'references/integration-workflow.svg',
    'scripts/parallel_check.py',
    'references/parallel-check.md',
    'references/parallel-check.example.json',
    'references/parallel-check-workflow.json',
    'references/parallel-check-workflow.svg',
    'scripts/task_handoff.py',
    'references/task-handoff.md',
    'references/task-handoff-workflow.json',
    'references/task-handoff-workflow.svg',
    'scripts/task_context.py',
    'references/task-context.md',
    'references/task-context-workflow.json',
    'references/task-context-workflow.svg',
    'references/roadmap.md',
    'references/roadmap-workflow.json',
    'references/roadmap-workflow.svg',
    'templates/ROADMAP.md.example',
    'scripts/init_roadmap.py',
    'scripts/render_roadmap.py',
    'templates/roadmap-demo.md',
    'references/roadmap-demo.html',
    'references/refactor-mode.md',
    'references/refactor-mode-workflow.json',
    'references/refactor-mode-workflow.svg',
    'references/implement-mode.md',
    'references/implement-mode-workflow.json',
    'references/implement-mode-workflow.svg',
    'references/demo-mode.md',
    'references/demo-mode-workflow.json',
    'references/demo-mode-workflow.svg',
    'references/design-mode.md',
    'references/design-mode-workflow.json',
    'references/design-mode-workflow.svg',
    'references/delivery-modes.md',
    'references/delivery-modes-workflow.json',
    'references/delivery-modes-workflow.svg',
    'references/delivery-mode.example.json',
    'scripts/delivery_mode.py',
    'references/product-discovery.md',
    'scripts/product_discovery.py',
    'templates/product-ui/START-HERE.md',
    'templates/product-ui/DESIGN.md',
    'templates/product-ui/discovery.md',
    'templates/product-ui/behavior.example.json',
    'templates/product-ui/index.html',
    'templates/product-ui/styles.css',
    'templates/product-ui/app.js',
    'references/docs-lifecycle.md',
    'references/docs-lifecycle.example.json',
    'references/docs-lifecycle-workflow.json',
    'references/docs-lifecycle-workflow.svg',
    'scripts/docs_lifecycle.py',
    'references/complex-systems.md',
    'references/complex-systems.example.json',
    'references/complex-systems-workflow.json',
    'references/complex-systems-workflow.svg',
    'examples/multi-node-order/START-HERE.md',
    'examples/multi-node-order/delivery-plan.json',
    'examples/multi-node-order/stock.go',
    'examples/multi-node-order/order.mjs',
    'examples/multi-node-order/notify.mjs',
    'examples/multi-node-order/state.mjs',
    'examples/multi-node-order/probe.mjs',
    'examples/multi-node-order/verify.py',
    'references/performance-modules.md',
    'references/performance-modules.example.json',
    'references/sensitive-modules.md',
    'references/sensitive-modules.example.json',
    'scripts/architecture_delivery.py',
    'scripts/performance_module_demo.py',
    'references/git-task-plan.example.json',
    'references/git-change-record.example.md',
    'scripts/git_task_plan.py',
)


def _copy(src: Path, stage: Path, relative: str | Path, substitutions=None):
    if not src.is_file():
        raise ValueError(f'Missing source: {src}')
    dst = stage / relative
    dst.parent.mkdir(parents=True, exist_ok=True)
    if substitutions:
        text = src.read_text(encoding='utf-8')
        for old, new in substitutions.items():
            text = text.replace(old, new)
        dst.write_text(text, encoding='utf-8')
    else:
        shutil.copy2(src, dst)


def _tree(src: Path, stage: Path, relative: str | Path, substitutions=None):
    for p in sorted(src.rglob('*')):
        if not p.is_file() or any(part in {'__pycache__', '.git', '.venv', 'node_modules'} for part in p.relative_to(src).parts):
            continue
        _copy(p, stage, Path(relative) / p.relative_to(src), substitutions)


def _commands(src, stage):
    # Legacy commands consist of immediate files inside named command folders.
    for directory in sorted(src.iterdir()) if src.is_dir() else ():
        if directory.is_dir():
            for file in sorted(directory.iterdir()):
                if file.is_file():
                    _copy(file, stage, Path('.cursor/commands') / directory.name / file.name)


def _render_raw(manifest, stage: Path, target: Path, options: dict[str, str]):
    """Render a fresh setup tree; all persistent writes are handled by setup."""
    src = manifest.path
    name = manifest.name
    stage.mkdir(parents=True, exist_ok=True)
    if name in NATIVE:
        command = [sys.executable, str(src / NATIVE[name]), str(stage)]
        if options.get('scenario'):
            command += ['--scenario', options['scenario']]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
        result = subprocess.run(command, env=env, capture_output=True, text=True, encoding='utf-8')
        if result.returncode:
            raise ValueError(f'Python initializer failed ({result.returncode}): {result.stdout}\n{result.stderr}')
        return
    if manifest.has_init_script and name not in LEGACY:
        raise ValueError(f'{name}: add a portable Python renderer before using setup; legacy init is unchanged')
    # Root files and native agent definitions retain the existing source layout.
    for file in ('CLAUDE.md', 'AGENTS.md', 'PROJECT_RULES.md', 'VIBE.md', 'README.md', 'CONTRIBUTING.md', '.cursorrules', '.editorconfig', '.gitignore'):
        if (src / file).is_file():
            _copy(src / file, stage, file)
    for directory in ('.claude/agents', '.codex/agents'):
        _tree(src / directory, stage, directory)
    if name == 'vibe-coding':
        _vibe(src, stage, target, options)
    elif name == 'auto-research':
        _research(src, stage, options)
    elif name == 'ui-testing':
        subst = {'{{UI_TESTING_MANIFEST}}': src.as_posix()}
        _tree(src / 'rules', stage, '.cursor/rules', subst)
        for scenario in options.get('scenario', '').split(','):
            if not scenario:
                continue
            base = src / 'scenarios' / scenario
            _tree(base / 'rules', stage, '.cursor/rules', subst)
            if (base / 'CLAUDE.md').is_file():
                _copy(base / 'CLAUDE.md', stage, 'CLAUDE.ui-testing.md')
    elif name == 'fund-proposal':
        _tree(src / 'rules', stage, '.cursor/rules')
        for file in ('skeleton', 'innovations', 'key_problems'):
            p = stage / f'outline/{file}.md'; p.parent.mkdir(parents=True, exist_ok=True); p.touch()
    else:
        _tree(src / 'rules', stage, '.cursor/rules', {'{{VIBE_MANIFEST}}': src.as_posix()})
        _commands(src / 'commands', stage)
        # A newly authored generic manifest explicitly ships its workflow assets.
        # This does not change the legacy generic init/add asset policy.
        _tree(src / 'references', stage, 'references')
        _tree(src / 'scripts', stage, 'scripts')
        _tree(src / 'templates', stage, 'templates')


def _research(src, stage, options):
    substitutions = {'${DEFAULT_OWNER}': options.get('owner') or 'researcher',
                     '${ORG_NAME}': options.get('org') or 'org',
                     '${REPO_NAME}': options.get('repo') or 'repo'}
    _tree(src / '.github', stage, '.github', substitutions)
    for directory in ('templates', 'references', 'writing', 'lifecycle'):
        _tree(src / directory, stage, directory)
    for name in ('writing_plan.py', 'research_workflow.py', 'stage_contract.py', 'visual_assets.py',
                 'figure_integrity.py', 'table_plan.py',
                 'table_ablation.py', 'experiment_stats.py', 'figure_smoke.py', 'latex_template_gate.py', 'render_idea_workflow.py', 'research_wiki.py'):
        _copy(src / 'scripts' / name, stage, 'scripts/' + name)


def _vibe(src, stage, target, options):
    provider = options.get('provider') or 'github'
    if provider not in {'git', 'github', 'gitlab', 'gitee', 'gitea'}:
        raise ValueError('Unknown code provider: ' + provider)
    command = [sys.executable, str(src / 'scripts/collaboration_mode.py'),
               str(target), '--stage', str(stage)]
    if 'collaboration' in options:
        command.append('--collaboration=' + options['collaboration'])
    config = subprocess.run(command, capture_output=True, text=True, encoding='utf-8',
                            env=dict(os.environ, PYTHONUTF8='1'))
    if config.returncode:
        raise ValueError(config.stderr.strip())
    # Copies instead of symlinks: no Windows Developer Mode/admin requirement.
    for name in ('AGENTS.md', 'CLAUDE.md'):
        _copy(src / 'VIBE.md', stage, name)
    subst = {'{{VIBE_MANIFEST}}': src.as_posix()}
    _tree(src / 'rules', stage, '.cursor/rules', subst)
    for scenario in filter(None, options.get('scenario', '').split(',')):
        _tree(src / 'scenarios' / scenario / 'rules', stage, '.cursor/rules', subst)
    guides = subprocess.run(
        [sys.executable, str(src / 'scripts/install_scenario_guides.py'), str(stage),
         '--scenarios=' + options.get('scenario', '')],
        capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'),
    )
    if guides.returncode:
        raise ValueError(guides.stderr.strip() or guides.stdout.strip())
    assets = ('references/codegraph-workflow.json', 'references/codegraph-workflow.svg', 'scripts/render_codegraph_workflow.py',
              'references/ui-usability.md', 'references/ui-usability-workflow.json', 'references/ui-usability-workflow.svg',
              'references/readme-guide.md', 'references/setup-guide.md', 'references/gitea-guide.md',
              'references/gitea-delivery-workflow.json', 'references/gitea-delivery-workflow.svg',
              'references/docs-readability-workflow.json',
              'references/docs-readability-workflow.svg', 'scripts/version_guard.py',
              'references/git-collaboration.md', 'references/git-collaboration-workflow.json',
              'references/git-collaboration-workflow.svg', 'scripts/git_collaboration.py',
              'scripts/vibe-post-commit.sh',
              'references/code-structure.md', 'references/code-structure.example.json',
              'references/code-structure-workflow.json', 'references/code-structure-workflow.svg',
              'scripts/check_structure.py', 'scripts/structure_contract.py',
              'scripts/structure_imports.py', 'scripts/structure_check.py',
              'scripts/vibe-quality-gate.sh')
    for relative in (*assets, *VIBE_WORKFLOW_ASSETS):
        _copy(src / relative, stage, relative)
    for directory in ('language-specs', 'decision-trees'):
        _tree(src / 'references' / directory, stage, '.cursor/references/' + directory)
    for name in ('branching-strategy', 'pages-guide', 'pr-conventions', 'readme-guide', 'release-process', 'tag-convention', 'lifecycle-guide', 'git-collaboration', 'gitea-guide'):
        if (src / f'references/{name}.md').is_file():
            _copy(src / f'references/{name}.md', stage, f'.cursor/references/{name}.md')
    for name in ('docs-readability-workflow.json', 'docs-readability-workflow.svg',
                 'git-collaboration-workflow.json', 'git-collaboration-workflow.svg',
                 'git-task-plan.example.json', 'git-change-record.example.md',
                 'gitea-delivery-workflow.json', 'gitea-delivery-workflow.svg'):
        _copy(src / 'references' / name, stage, '.cursor/references/' + name)
    _commands(src / 'commands', stage)
    _tree(src / 'templates', stage, '.cursor/templates')
    if provider == 'github':
        replacements = {'${DEFAULT_OWNER}': options.get('owner') or 'default-owner',
                        '${ORG_NAME}': options.get('org') or 'org', '${REPO_NAME}': options.get('repo') or 'repo',
                        '${SECURITY_EMAIL}': options.get('email') or 'security@example.com'}
        _tree(src / '.github', stage, '.github', replacements)
    elif provider == 'gitlab':
        _copy(src / 'platforms/gitlab/.gitlab-ci.yml', stage, '.gitlab-ci.yml')
    elif provider == 'gitee':
        _tree(src / 'platforms/gitee/.workflow', stage, '.workflow')
    elif provider == 'gitea':
        _tree(src / 'platforms/gitea/.gitea', stage, '.gitea')
        _copy(src / 'platforms/gitea/scripts/gitea_static_site.py', stage, 'scripts/gitea_static_site.py')
    # Reuse version validation against existing project metadata, not a default
    # version invented by the setup renderer. Only a temporary tree is touched.
    for relative in ('VERSION', 'CHANGELOG.md', 'package.json', 'pyproject.toml'):
        if (target / relative).is_file():
            _copy(target / relative, stage, relative)
    result = subprocess.run([sys.executable, str(src / 'scripts/init_version.py'), str(stage)],
                            env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1'),
                            capture_output=True, text=True, encoding='utf-8')
    if result.returncode:
        raise ValueError(result.stdout + result.stderr)
    # Existing package metadata is an input, not a generated setup resource.
    for relative in ('package.json', 'pyproject.toml'):
        (stage / relative).unlink(missing_ok=True)


def render(manifest, stage: Path, target: Path, options: dict[str, str]):
    """Publish a harness-independent tree; legacy formats are migration input."""
    from .harness_rules import compile_bundle
    _render_raw(manifest, stage, target, options)
    if (manifest.path / 'VIBE.md').is_file() and not (stage / 'VIBE.md').exists():
        _copy(manifest.path / 'VIBE.md', stage, 'VIBE.md')
    compile_bundle(manifest, stage, options, strip_cursor=True)
