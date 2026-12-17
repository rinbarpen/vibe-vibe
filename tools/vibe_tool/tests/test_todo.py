"""Offline checks for project-owned To-Do files and host dispatch candidates."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from vibe_tool.discovery import discover_manifests
from vibe_tool.manifest import init_manifest, add_manifest
from vibe_tool.project_sync import update_project
from vibe_tool.project_update import update_manifest
from vibe_tool.setup import check, setup
from vibe_tool.todo import plan, SETTINGS, TASKS, MARKER

ROOT = Path(__file__).resolve().parents[3]


def task(key, **changes):
    return dict({'id': key, 'title': '检查 ' + key, 'acceptance': '列出差异',
                 'status': 'pending', 'depends_on': []}, **changes)


class TodoTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = self.root / 'repo'
        self.project = self.root / 'project'
        self.project.mkdir()
        (self.repo / 'skills').mkdir(parents=True)
        (self.repo / 'mine').mkdir()
        self.source = self.repo / 'manifests/git-manager'
        shutil.copytree(ROOT / 'manifests/git-manager', self.source)
        env = patch.dict(os.environ, VIBE_PROJECTS_FILE=str(self.root / 'registry.json'))
        env.start()
        self.addCleanup(env.stop)
        redirect = contextlib.redirect_stdout(io.StringIO())
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def tasks(self, *tasks):
        (self.project / TASKS).write_text(json.dumps({'tasks': tasks}), encoding='utf-8')

    def limit(self, value, root=None):
        ((root or self.project) / SETTINGS).write_text(json.dumps({'subagent_max_depth': value}), encoding='utf-8')

    def test_contract_at_every_entry_and_ledger(self):
        rules = (ROOT / 'docs/todo-contract.md').read_text(encoding='utf-8').strip()
        for manifest in discover_manifests(ROOT / 'manifests'):
            with self.subTest(name=manifest.name):
                ledger = (manifest.path / 'VIBE.md').read_text(encoding='utf-8')
                self.assertEqual(ledger.count(rules), 1)
                for name in ('AGENTS.md', 'CLAUDE.md'):
                    text = (manifest.path / name).read_text(encoding='utf-8')
                    # Windows checkouts may expose a tracked symlink as its target text.
                    if manifest.name == 'vibe-coding' and text.strip() == 'VIBE.md':
                        text = ledger
                    self.assertIn('[VIBE.md](VIBE.md)', text)
                    self.assertIn('subagent_max_depth', text)
                    self.assertNotIn('不递归派工', text)

    def test_depth_is_independent_of_parallelism_and_reads_settings_each_time(self):
        self.tasks(task('A'), task('B'), task('C', depends_on=['A']),
                   task('D', status='blocked', reason='需要材料'), task('E', status='review'))
        self.assertEqual(plan(self.project)['candidates'], ['A', 'B'])
        self.limit(0)
        result = plan(self.project)
        self.assertEqual(result['ready'], ['A', 'B'])
        self.assertEqual(result['candidates'], [])
        self.tasks(task('A', status='running', owner='host-1'), task('B', parent='A'),
                   task('C', parent='A', status='running', owner='host-2'), task('D', parent='C'))
        self.limit(1)
        self.assertEqual(plan(self.project, 'A')['candidates'], [])
        self.limit(2)
        self.assertEqual(plan(self.project, 'A')['candidates'], ['B'])
        self.assertEqual(plan(self.project, 'C')['candidates'], [])
        self.limit(3)
        self.assertEqual(plan(self.project, 'C')['candidates'], ['D'])
        with self.assertRaises(ValueError):
            plan(self.project, 'B')
        self.tasks(task('A', status='done', evidence='review.txt'), task('C', depends_on=['A']))
        self.assertEqual(plan(self.project)['ready'], ['C'])

    def test_invalid_state_does_not_dispatch(self):
        self.tasks(task('A'))
        for invalid in (True, -1, 2.5, '2', None):
            self.limit(invalid)
            with self.assertRaisesRegex(ValueError, 'subagent_max_depth'):
                plan(self.project)
        self.limit(1)
        for items in ([task('A'), task('A')], [task('A', status='done')],
                      [task('A', status='blocked')], [task('A', parent='missing')],
                      [task('A', depends_on=['B'])],
                      [task('A', depends_on=['B']), task('B', depends_on=['A'])],
                      [task('A'), task('B', parent='A', depends_on=['A'])],
                      [task('A', status='done', evidence='x'), task('B', parent='A')]):
            self.tasks(*items)
            with self.subTest(items=items), self.assertRaises(ValueError):
                plan(self.project)

    def test_cli_completion_check_is_read_only(self):
        for items, expected in (([], 1), ([task('A')], 1), ([task('A', status='done')], 1),
                                ([task('A', status='done', evidence='report.txt:2')], 0)):
            self.tasks(*items)
            original = (self.project / TASKS).read_bytes()
            result = subprocess.run(
                [sys.executable, '-m', 'vibe_tool', 'todo', str(self.project), '--check', '--json'],
                cwd=ROOT, env={**os.environ, 'PYTHONPATH': str(ROOT / 'tools/vibe_tool/src'),
                               'PYTHONUTF8': '1'}, capture_output=True, encoding='utf-8')
            self.assertEqual(result.returncode, expected, result.stderr)
            if result.stdout:
                self.assertEqual(json.loads(result.stdout)['complete'], not expected)
            else:
                self.assertIn('evidence', result.stderr)
            self.assertEqual(original, (self.project / TASKS).read_bytes())

    def test_sync_detects_rule_drift_and_preserves_ledger_entries(self):
        (self.repo / 'docs').mkdir()
        for name in ('todo-contract.md', 'multi-llm-contract.md'):
            shutil.copy2(ROOT / 'docs' / name, self.repo / 'docs' / name)
        ledger = self.source / 'VIBE.md'
        original = ledger.read_bytes() + b'| existing project delivery |\n'
        drift = original.replace(b'subagent_max_depth', b'outdated_setting')
        ledger.write_bytes(drift)
        cmd = [sys.executable, str(ROOT / 'scripts/sync-multi-llm-contract.py'), '--root', str(self.repo)]
        self.assertEqual(subprocess.run(cmd + ['--check'], capture_output=True).returncode, 1)
        self.assertEqual(ledger.read_bytes(), drift)
        subprocess.run(cmd + ['--write'], check=True, capture_output=True)
        self.assertEqual(ledger.read_bytes(), original)

    def test_setup_and_refresh_preserve_edits_and_ledger(self):
        self.limit(2, self.repo)
        args = (self.repo, 'git-manager', self.project)
        self.assertEqual(setup(*args, dry_run=True), 0)
        self.assertFalse(list(self.project.iterdir()))
        self.assertEqual(setup(*args), 0)
        self.assertEqual(plan(self.project)['subagent_max_depth'], 2)
        self.assertEqual(plan(self.project)['tasks'], [])
        for name in ('AGENTS.md', 'CLAUDE.md'):
            self.assertIn('[VIBE.md](VIBE.md)', (self.project / name).read_text(encoding='utf-8'))
        self.tasks(task('T1'))
        self.limit(3)
        self.limit(0, self.repo)
        with (self.project / 'VIBE.md').open('a', encoding='utf-8') as ledger:
            ledger.write('User delivery record.\n')
        original = {name: (self.project / name).read_bytes() for name in (SETTINGS, TASKS, 'VIBE.md')}
        self.assertEqual(check(self.project), 0)
        self.assertEqual(setup(*args), 0)
        self.assertEqual(update_project(self.repo, self.project, manifests=['git-manager']), 0)
        self.assertEqual(check(self.project), 0)
        for name, data in original.items():
            self.assertEqual((self.project / name).read_bytes(), data)

    def test_existing_ledger_and_seed_rollback(self):
        ledger = self.project / 'VIBE.md'
        ledger.write_bytes(b'private ledger\r\n')
        self.assertEqual(setup(self.repo, 'git-manager', self.project, agent='generic'), 0)
        self.assertEqual(ledger.read_bytes(), b'private ledger\r\n')
        fallback = self.project / 'rules/git-manager/VIBE.md'
        self.assertIn(MARKER, fallback.read_text(encoding='utf-8'))
        self.assertIn('rules/git-manager/VIBE.md', (self.project / 'AGENTS.md').read_text(encoding='utf-8'))
        restore = next((self.project / '.vibe-tool/backups').glob('*/restore.py'))
        subprocess.run([sys.executable, str(restore)], check=True, capture_output=True)
        for name in (TASKS, SETTINGS, 'rules/git-manager/VIBE.md'):
            self.assertFalse((self.project / name).exists())
        self.assertEqual(ledger.read_bytes(), b'private ledger\r\n')

    def test_legacy_init_add_and_refresh(self):
        for install in (init_manifest, add_manifest):
            project = self.root / install.__name__
            project.mkdir()
            self.assertEqual(install(self.repo / 'manifests', 'git-manager', project), 0)
            self.assertEqual(plan(project)['subagent_max_depth'], 1)
            self.limit(4, project)
            (project / TASKS).write_text('{"tasks": []}', encoding='utf-8')
            self.assertEqual(update_manifest(self.repo, 'git-manager', project), 0)
            self.assertEqual(plan(project)['subagent_max_depth'], 4)
            self.assertEqual((project / TASKS).read_text(encoding='utf-8'), '{"tasks": []}')
