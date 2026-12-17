"""Shared contract: discovery, drift detection, and real delivery paths."""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from vibe_tool.discovery import discover_manifests
from vibe_tool.manifest import add_manifest, init_manifest
from vibe_tool.manifest_update import render_manifest
from vibe_tool.portable import render
from vibe_tool.project_update import update_manifest
from vibe_tool.setup import _import_block, setup

ROOT = Path(__file__).resolve().parents[3]
SYNC = ROOT / 'scripts/sync-collaboration-contract.py'
CONTRACT = (ROOT / 'docs/collaboration-contract.md').read_text(encoding='utf-8').strip()
MULTI = (ROOT / 'docs/multi-llm-contract.md').read_text(encoding='utf-8').strip()
MULTI_SYNC = ROOT / 'scripts/sync-multi-llm-contract.py'

# These manifests share a domain-specific dispatch paragraph across host entries.
DISPATCH_PAIRS = {
    'auto-research': ('paper-claim-audit', 'citation-audit'),
    'fund-proposal': ('创新依据', '可行性'),
    'game-design': ('系统设计', '关卡设计'),
    'git-manager': ('explore', 'code-reviewer'),
    'market-analysis': ('市场数据', '政策原文'),
    'novel-writing': ('logician', 'editor'),
    'office': ('报告', '演示稿'),
    'product-requirements': ('用户场景', '验收缺口'),
    'social-media': ('content-researcher', 'style-optimizer'),
    'tutor': ('原文定位', '独立验算'),
    'ui-testing': ('组件单测', '页面 E2E'),
    'unity-game': ('玩法代码', '测试'),
    'vibe-coding': ('双轴评审', '可维护性'),
    'writing': ('资格与否决项', '评分与提交要求'),
}


class CollaborationContractTests(unittest.TestCase):
    def test_dispatch_requires_real_parallel_calls_and_verified_handoffs(self):
        for rule in ('至少两个互不冲突的就绪任务', '同时启动至少两个子 Agent',
                     '先发完本批再等待', '确认旧任务停止后再移交写权限',
                     '串行推进', '不以自查替代'):
            self.assertIn(rule, MULTI)
        bid = ROOT / 'manifests/writing/references/bid-contract.md'
        self.assertNotIn('默认顺序执行', bid.read_text(encoding='utf-8'))

    def test_contract_is_explicitly_scoped_to_gpt_models(self):
        self.assertIn('适用范围：GPT 模型', CONTRACT)
        self.assertIn('不根据工具、客户端或 harness 名称猜测模型', CONTRACT)
        self.assertIn('其他模型继续遵循项目原有契约', CONTRACT)
        self.assertIn('不改变更高优先级的指令、宿主权限和实际授权边界', CONTRACT)

    def test_multi_model_sync_drift_and_restore(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'docs').mkdir(); (root / 'manifests/example').mkdir(parents=True)
            (root / 'docs/multi-llm-contract.md').write_text('Model-neutral rules.\n', encoding='utf-8')
            entry = root / 'manifests/example/AGENTS.md'
            entry.write_bytes(b'# Existing\r\n')
            command = [sys.executable, str(MULTI_SYNC), '--root', str(root)]
            before = entry.read_bytes()
            self.assertEqual(subprocess.run(command + ['--check'], capture_output=True).returncode, 1)
            self.assertEqual(entry.read_bytes(), before)
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 0)
            written = entry.read_bytes()
            self.assertTrue(written.startswith(before))
            self.assertNotIn(b'\n', written.replace(b'\r\n', b''))
            self.assertEqual(subprocess.run(command + ['--check'], capture_output=True).returncode, 0)
            self.assertEqual(entry.read_bytes(), written)
            entry.write_bytes(written.replace(b'Model-neutral rules.', b'Drift.'))
            self.assertEqual(subprocess.run(command + ['--check'], capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 0)
            self.assertEqual(entry.read_bytes(), written)
            entry.write_bytes(written.replace(b'<!-- vibe:multi-llm-contract:end -->', b''))
            malformed = entry.read_bytes()
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 2)
            self.assertEqual(entry.read_bytes(), malformed)

    def test_each_task_template_contains_all_requested_fields(self):
        template = '''本次任务：

【目标与交付物】
要解决的问题：
最终需要交付的代码、文件、分析或实验结果：

【范围与约束】
允许修改或执行的范围：
需要保留的行为、接口、数据或既有约定：
本次明确不包含的工作：

【验收标准】
用什么实际结果判断完成：
必须通过的检查或需要回答的问题：

【预算与授权】
时间、算力、费用或重试预算：
对长时间运行、部署、发布及其他对外操作的授权范围：

【停止条件】
出现哪些结果、资源消耗或环境问题时应停止：

请依据上述要求直接推进。一般实现细节由你结合项目现状决定；缺失信息确实影响目标、授权、关键正确性或显著成本时，再向我提出具体问题。最终交付实际结果、验证证据和必要限制。'''
        self.assertIn(template, CONTRACT)
        self.assertIn('不得将空白字段视为新增授权', CONTRACT)
        self.assertIn('用户不需要逐项填写', CONTRACT)

    def test_checked_in_entries_match_and_check_is_read_only(self):
        result = subprocess.run([sys.executable, str(SYNC), '--check'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for manifest in discover_manifests(ROOT / 'manifests'):
            with self.subTest(manifest=manifest.name):
                entry = (manifest.path / 'VIBE.md' if manifest.name == 'vibe-coding' else
                         next(manifest.path / name for name in ('AGENTS.md', 'CLAUDE.md', 'PROJECT_RULES.md')
                              if (manifest.path / name).is_file()))
                self.assertIn(CONTRACT, entry.read_text(encoding='utf-8'))
                self.assertIn(MULTI, entry.read_text(encoding='utf-8'))

    def test_sync_detects_missing_and_drift_without_modifying_other_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'docs').mkdir(); (root / 'manifests/sample').mkdir(parents=True)
            (root / 'docs/collaboration-contract.md').write_text('A shared rule.\n', encoding='utf-8')
            entry = root / 'manifests/sample/PROJECT_RULES.md'
            entry.write_text('# Existing rules\n\n\n', encoding='utf-8')
            command = [sys.executable, str(SYNC), '--root', str(root)]
            before = entry.read_bytes()
            self.assertEqual(subprocess.run(command + ['--check'], capture_output=True).returncode, 1)
            self.assertEqual(entry.read_bytes(), before)
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 0)
            self.assertTrue(entry.read_bytes().startswith(before))
            self.assertIn('A shared rule.', entry.read_text(encoding='utf-8'))
            written = entry.read_bytes()
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 0)
            self.assertEqual(entry.read_bytes(), written)
            entry.write_text(entry.read_text(encoding='utf-8').replace('A shared rule.', 'Drift.'), encoding='utf-8')
            self.assertEqual(subprocess.run(command + ['--check'], capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 0)
            self.assertEqual(entry.read_bytes(), written)
            entry.write_text(entry.read_text(encoding='utf-8').replace('<!-- vibe:collaboration-contract:end -->', ''), encoding='utf-8')
            malformed = entry.read_bytes()
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 2)
            self.assertEqual(entry.read_bytes(), malformed)

    def test_every_portable_render_contains_complete_contract(self):
        for manifest in discover_manifests(ROOT / 'manifests'):
            with self.subTest(manifest=manifest.name), tempfile.TemporaryDirectory() as directory:
                base = Path(directory)
                stage = base / 'stage'
                render(manifest, stage, base / 'project', {'provider': 'git', 'scenario': ''})
                entries = [name for name in ('AGENTS.md', 'CLAUDE.md') if (stage / name).is_file()]
                route = None
                if manifest.name in DISPATCH_PAIRS:
                    source = (manifest.path / 'AGENTS.md').read_text(encoding='utf-8')
                    route = source.partition('<!-- vibe:dispatch:roles -->')[2].partition('<!-- vibe:dispatch:end -->')[0].strip()
                    for term in DISPATCH_PAIRS[manifest.name]:
                        self.assertIn(term, route)
                    self.assertIn(route.encode(), source.encode()[:32768])
                for relative in (*entries, f'rules/{manifest.name}/CONTRACT.md'):
                    content = (stage / relative).read_text(encoding='utf-8')
                    self.assertIn(CONTRACT, content, relative)
                    self.assertIn(MULTI, content, relative)
                    if route is not None:
                        self.assertIn(route, content, relative)
                        host = 'claude' if relative == 'CLAUDE.md' else 'codex'
                        block = _import_block(manifest.name, relative, host, content)
                        self.assertIn('请使用 subagents', block)
                        self.assertIn('同批启动至少两个子代理', block)
                        self.assertIn(route, block)
                        self.assertNotIn(CONTRACT, block)

    def test_crlf_entries_remain_crlf_and_check_without_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'docs').mkdir(); (root / 'manifests/example').mkdir(parents=True)
            (root / 'docs/collaboration-contract.md').write_bytes(b'First rule.\r\nSecond rule.\r\n')
            entry = root / 'manifests/example/AGENTS.md'
            before = b'# Existing instruction\r\n\r\n'
            entry.write_bytes(before)
            command = [sys.executable, str(SYNC), '--root', str(root)]
            self.assertEqual(subprocess.run(command + ['--write'], capture_output=True).returncode, 0)
            after = entry.read_bytes()
            self.assertTrue(after.startswith(before))
            self.assertNotIn(b'\n', after.replace(b'\r\n', b''))
            self.assertEqual(subprocess.run(command + ['--check'], capture_output=True).returncode, 0)
            self.assertEqual(entry.read_bytes(), after)

    @unittest.skipIf(os.name == 'nt', 'Legacy manifest scripts require a POSIX shell')
    def test_every_legacy_update_renderer_contains_complete_contract(self):
        for manifest in discover_manifests(ROOT / 'manifests'):
            with self.subTest(manifest=manifest.name), tempfile.TemporaryDirectory() as directory:
                # macOS may expose the OS-managed temp parent through a symlink;
                # pass a canonical fixture path without weakening the staging guard.
                base = Path(directory).resolve()
                stage, target = base / 'stage', base / 'project'
                target.mkdir()
                with contextlib.redirect_stdout(io.StringIO()):
                    resources = render_manifest(manifest, stage, target, {'provider': 'git', 'scenario': ''})
                for name in ('AGENTS.md', 'CLAUDE.md'):
                    self.assertIn(Path(name), resources)
                    self.assertIn(CONTRACT, (stage / name).read_text(encoding='utf-8'))
                    self.assertIn(MULTI, (stage / name).read_text(encoding='utf-8'))

    def test_setup_legacy_init_add_update_and_restore(self):
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()):
            base = Path(directory)
            with patch.dict(os.environ, {'VIBE_PROJECTS_FILE': str(base / 'registry.json')}):
                # These exercise real transactions and avoid unrelated skill dependencies.
                for manifest in ('git-manager', 'game-design'):
                    target = base / ('setup-' + manifest)
                    self.assertEqual(setup(ROOT, manifest, target, agent='both'), 0)
                    for entry in ('AGENTS.md', 'CLAUDE.md'):
                        root = (target / entry).read_text(encoding='utf-8')
                        self.assertEqual(root.count('请使用 subagents'), 1)
                        for term in DISPATCH_PAIRS[manifest]:
                            self.assertIn(term, root)
                    for relative in (f'AGENTS.vibe-{manifest}.md', f'CLAUDE.vibe-{manifest}.md',
                                     f'rules/{manifest}/CONTRACT.md'):
                        self.assertIn(CONTRACT, (target / relative).read_text(encoding='utf-8'))
                        self.assertIn(MULTI, (target / relative).read_text(encoding='utf-8'))
                first = base / 'legacy-init'
                self.assertEqual(init_manifest(ROOT / 'manifests', 'git-manager', first), 0)
                self.assertIn(CONTRACT, (first / 'AGENTS.md').read_text(encoding='utf-8'))
                self.assertIn(MULTI, (first / 'AGENTS.md').read_text(encoding='utf-8'))
                second = base / 'legacy-add'; second.mkdir()
                (second / 'existing.txt').write_text('preserve me', encoding='utf-8')
                self.assertEqual(add_manifest(ROOT / 'manifests', 'git-manager', second), 0)
                self.assertIn(CONTRACT, (second / 'CLAUDE.md').read_text(encoding='utf-8'))
                self.assertIn(MULTI, (second / 'CLAUDE.md').read_text(encoding='utf-8'))
                # Emulate an older installed entry; update adds the contract and
                # the generated standalone restore recovers the exact old bytes.
                old = b'# Existing project instruction\n'
                (second / 'AGENTS.md').write_bytes(old)
                self.assertEqual(update_manifest(ROOT, 'git-manager', second), 0)
                self.assertIn(CONTRACT, (second / 'AGENTS.md').read_text(encoding='utf-8'))
                self.assertIn(MULTI, (second / 'AGENTS.md').read_text(encoding='utf-8'))
                restore = next((second / '.vibe-tool/backups').glob('*/restore.py'))
                result = subprocess.run([sys.executable, str(restore)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual((second / 'AGENTS.md').read_bytes(), old)
                self.assertEqual((second / 'existing.txt').read_text(encoding='utf-8'), 'preserve me')


if __name__ == '__main__':
    unittest.main()
