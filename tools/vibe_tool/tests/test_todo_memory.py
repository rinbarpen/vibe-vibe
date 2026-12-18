"""Real CLI restart, storage and graph checks without a model session."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from vibe_tool import todo_memory as memory
from vibe_tool.todo import seed_changes
from vibe_tool.discovery import resolve_manifest

ROOT = Path(__file__).resolve().parents[3]


class TaskMemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'work project'
        self.root.mkdir()
        self.store = self.root / '.vibe'
        self.file = self.root / 'VIBE.todo.json'
        self.artifact = self.root / '核对.txt'
        self.artifact.write_bytes(b'ok')
        self.tasks = [
            dict(id='T1', title='Writing & <Word>', status='running', owner='lead',
                 depends_on=[], acceptance='核对章节间引用'),
            dict(id='T2', parent='T1', title='Excel', status='done', evidence='核对.txt',
                 artifacts=['核对.txt'], depends_on=[], acceptance='公式重算'),
            dict(id='T3', parent='T1', title='PowerPoint', status='pending',
                 depends_on=['T2'], acceptance='逐页渲染'),
            dict(id='T4', title='建模', status='blocked', reason='确认单位',
                 depends_on=[], acceptance='检查源场景'),
        ]
        self.save()

    def save(self):
        self.file.write_text(json.dumps(dict(goal='写作交付', decisions=['保留原件'], tasks=self.tasks)),
                             encoding='utf-8')

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, '-m', 'vibe_tool', 'todo', *args, '--json'],
                                cwd=self.root, capture_output=True, encoding='utf-8',
                                env={**os.environ, 'PYTHONPATH': str(ROOT / 'tools/vibe_tool/src'),
                                     'PYTHONUTF8': '1'})
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        return json.loads(result.stdout) if result.stdout else result.stderr

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_restart_in_fresh_process_and_read_only_queries(self):
        self.assertEqual(self.cli('checkpoint', '--note', '继续 T3')['seq'], 1)
        before = self.snapshot()
        resumed = self.cli('resume')
        self.assertEqual(resumed['project']['decisions'], ['保留原件'])
        self.assertEqual(resumed['reconcile_running'], ['T1'])
        self.assertEqual(resumed['last_checkpoint']['note'], '继续 T3')
        self.assertEqual(self.cli('status', '--parent', 'T1')['ready'], ['T3'])
        self.assertEqual(self.cli('show', 'T4')['reason'], '确认单位')
        self.assertEqual([x['depth'] for x in self.cli('tree')], [0, 1, 1, 0])
        self.assertFalse(self.cli('verify')['issues'])
        self.assertEqual(before, self.snapshot())
        for name in ('context', 'decisions', 'progress', 'handover', 'tasks/T1/context',
                     'tasks/T1/task', 'tasks/T2/result', 'tasks/T4/progress'):
            self.assertTrue((self.store / (name + '.md')).is_file())

    def test_graph_edges_status_and_drift(self):
        self.cli('graph', '--check', status=1)
        self.assertFalse(self.store.exists())
        self.cli('graph', '--format', 'svg')
        svg = self.store / 'graph/tasks.svg'
        doc = ET.parse(svg)
        edges = {(e.get('data-from'), e.get('data-to'), e.get('data-kind'))
                 for e in doc.iter() if e.get('data-kind')}
        self.assertEqual(edges, {('T1', 'T2', 'parent'), ('T1', 'T3', 'parent'), ('T2', 'T3', 'requires')})
        self.assertIn('Writing & <Word>', ''.join(doc.getroot().itertext()))
        self.assertIn('确认单位', ''.join(doc.getroot().itertext()))
        mmd = svg.with_suffix('.mmd')
        self.assertFalse(mmd.exists())
        self.cli('graph')
        self.assertIn('-. parent .->', mmd.read_text(encoding='utf-8'))
        self.assertIn('-->|requires|', mmd.read_text(encoding='utf-8'))
        self.tasks[2].update(status='running', owner='sub-3')
        self.save()
        before = self.snapshot()
        self.assertEqual(len(self.cli('graph', '--check', status=1)['drift']), 2)
        self.assertEqual(before, self.snapshot())
        self.cli('checkpoint')
        self.assertFalse(self.cli('graph', '--check')['drift'])
        self.assertIn('sub-3', svg.read_text(encoding='utf-8'))

    def test_history_is_append_only_and_stale_does_not_release_owner(self):
        self.tasks[0]['updated_at'] = '2020-01-01T01:00:00Z'
        self.save()
        memory.checkpoint(self.root)
        log = self.store / memory.LOG
        first = log.read_bytes()
        self.tasks[2].update(status='running', owner='agent-B')
        self.save()
        memory.checkpoint(self.root, '派工')
        self.assertTrue(log.read_bytes().startswith(first))
        self.assertEqual(self.cli('history')[1]['changed'], ['T3'])
        self.assertEqual(self.cli('stale', status=1)['stale'][0]['owner'], 'lead')
        self.assertEqual(self.cli('show', 'T1')['status'], 'running')
        self.assertIsNone(memory.checkpoint(self.root, automatic=True))

    def test_corrupt_or_missing_live_data_uses_last_snapshot_without_writes(self):
        memory.checkpoint(self.root)
        for text in ('{', '{"tasks": []}', None):
            if text:
                self.file.write_text(text)
            else:
                self.file.unlink()
            before = self.snapshot()
            result = self.cli('resume', status=1)
            self.assertEqual(result['tasks'], self.tasks)
            self.assertFalse(result['candidates'])
            self.assertTrue(result['issues'])
            self.assertEqual(before, self.snapshot())

    def test_invalidated_artifact_and_damaged_checkpoint(self):
        memory.checkpoint(self.root)
        self.artifact.write_bytes(b'changed')
        self.assertIn('Changed file', str(self.cli('verify', status=1)['issues']))
        with self.assertRaisesRegex(ValueError, 'reopen'):
            memory.checkpoint(self.root)
        self.artifact.unlink()
        self.assertIn('missing', str(self.cli('resume', status=1)['issues']))
        next((self.store / 'checkpoints').glob('*.json')).write_text('{}')
        self.assertIn('digest mismatch', self.cli('verify', status=1))

    def test_unsafe_paths_and_unmanaged_notes(self):
        self.tasks[-1]['id'] = '../../outside'
        self.save()
        memory.checkpoint(self.root)
        self.assertFalse((self.root / 'outside').exists())
        note = self.store / 'decisions.md'
        note.write_text('private notes')
        with self.assertRaisesRegex(ValueError, 'Unmanaged'):
            memory.checkpoint(self.root)
        self.assertEqual(note.read_text(), 'private notes')
        self.tasks[1]['artifacts'] = ['../unrelated']
        self.save()
        with self.assertRaisesRegex(ValueError, 'project-relative'):
            memory.checkpoint(self.root)

    def test_missing_tasks_do_not_become_a_new_baseline(self):
        memory.checkpoint(self.root)
        self.tasks.pop()
        self.save()
        with self.assertRaisesRegex(ValueError, 'T4'):
            memory.checkpoint(self.root)
        self.assertEqual(len(self.cli('history')), 1)

    def test_resume_reports_git_baseline_change(self):
        def git(*args):
            subprocess.run(['git', '-c', 'user.name=test', '-c', 'user.email=test@example.invalid',
                            '-c', 'commit.gpgSign=false', *args], cwd=self.root, check=True,
                           capture_output=True)
        git('init')
        git('add', 'VIBE.todo.json')
        git('commit', '-m', 'baseline')
        memory.checkpoint(self.root)
        git('commit', '--allow-empty', '-m', 'after handoff')
        report = self.cli('resume', status=1)
        self.assertNotEqual(report['git']['head'], report['checkpoint_git']['head'])
        self.assertIn('HEAD changed', str(report['issues']))
        self.assertFalse(report['candidates'])

    def test_symlink_storage_boundary(self):
        try:
            self.store.symlink_to(self.root.parent, target_is_directory=True)
        except OSError:
            self.skipTest('Symlinks unavailable')
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            memory.checkpoint(self.root)
        self.assertFalse((self.root.parent / 'history').exists())

    def test_watch_saves_new_states_only(self):
        def edits(_):
            if self.tasks[0].get('progress'):
                raise KeyboardInterrupt
            self.tasks[0]['progress'] = '第 1 章'
            self.save()
        from vibe_tool.cli import _build_parser
        args = _build_parser().parse_args(['todo', 'watch', str(self.root)])
        with patch.object(memory.time, 'sleep', side_effect=edits), patch('builtins.print'):
            self.assertEqual(memory.run(args), 0)
        self.assertEqual(len(self.cli('history')), 2)
        self.assertIn('第 1 章', (self.store / 'tasks/T1/progress.md').read_text(encoding='utf-8'))

    def test_upgrade_keeps_business_ledger_and_checkpoint(self):
        memory.checkpoint(self.root)
        ledger = self.root / 'VIBE.md'
        ledger.write_text('<!-- vibe:todo:begin -->old<!-- vibe:todo:end -->\nLedger')
        before = self.snapshot()
        manifest = resolve_manifest(ROOT / 'manifests', 'writing')
        stage = self.root.parent / 'stage'
        list(seed_changes(manifest, self.root, stage))
        self.assertIn('vibe todo resume', (stage / 'rules/writing/VIBE.md').read_text(encoding='utf-8'))
        self.assertEqual(before, self.snapshot())

    def test_standalone_skill_rules_and_office_routes(self):
        rules = (ROOT / 'docs/todo-contract.md').read_text(encoding='utf-8').strip()
        for skill in ('z-writing', '3d-modeling-studio', 'office', 'omnisheet',
                      'omnippt', 'unity-game-development/unity-game-production/unity-game-modeling'):
            folder = ROOT / 'mine' / skill
            self.assertIn('[VIBE.md](VIBE.md)', (folder / 'SKILL.md').read_text(encoding='utf-8'))
            self.assertIn(rules, (folder / 'VIBE.md').read_text(encoding='utf-8'))
        for fmt in ('docx', 'xlsx', 'pptx'):
            entry = ROOT / 'mine/office' / fmt / 'CLAUDE.md'
            self.assertIn('[VIBE.md](../VIBE.md)', entry.read_text(encoding='utf-8'))
