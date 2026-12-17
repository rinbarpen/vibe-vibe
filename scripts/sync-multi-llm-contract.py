#!/usr/bin/env python3
"""Synchronize the model-neutral orchestration overlay into manifest entries."""
from __future__ import annotations
import argparse
import importlib.util
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('shared_sync', REPO / 'scripts/sync-collaboration-contract.py')
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
shared.BEGIN = '<!-- vibe:multi-llm-contract:begin -->'
shared.END = '<!-- vibe:multi-llm-contract:end -->'

# Kept near the start of legacy entries and inlined by setup in the host import.
DISPATCH = '<!-- vibe:dispatch:begin -->'
ROLES = '<!-- vibe:dispatch:roles -->'
END = '<!-- vibe:dispatch:end -->'
REQUEST = ('请使用 subagents 并行执行本项目任务。主代理先按依赖拆分；有两项以上独立就绪工作且宿主与预算允许时，'
           '立即用原生委派工具同批启动至少两个子代理，不等用户再次指定。每个子代理只处理分配的范围，不递归派工。'
           '主代理等待实际结果，合并并复验。简单任务直接做；受限时说明原因并串行处理，保留必需的审查和审批。')


def sync_dispatch(text, name):
    """Refresh only the common request, leaving the manifest's role assignments intact."""
    markers = (DISPATCH, ROLES, END)
    if not any(marker in text for marker in markers):
        return text
    if (any(text.count(marker) != 1 for marker in markers)
            or not text.index(DISPATCH) < text.index(ROLES) < text.index(END)):
        raise ValueError(f'{name}: malformed dispatch markers')
    nl = '\r\n' if '\r\n' in text else '\n'
    return text[:text.index(DISPATCH) + len(DISPATCH)] + nl + REQUEST + nl * 2 + text[text.index(ROLES):]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=REPO)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true')
    group.add_argument('--write', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        contract = (root / 'docs/multi-llm-contract.md').read_text(encoding='utf-8').strip()
        if not contract or shared.BEGIN in contract or shared.END in contract:
            raise ValueError('Canonical multi-model contract is empty or contains reserved markers')
        block = shared.BEGIN + '\n' + contract + '\n' + shared.END
        # The overlay is for manifests, not the repository's own agent policy.
        paths = [p for p in shared.targets(root) if p.is_relative_to(root / 'manifests')]
        changes = []
        for path in paths:
            with path.open(encoding='utf-8', newline='') as source:
                original = source.read()
            result = shared.updated(original, block, str(path.relative_to(root)))
            result = sync_dispatch(result, path.relative_to(root))
            if original != result:
                changes.append((path, result))
        if args.check:
            for path, _ in changes:
                print('DRIFT ' + str(path.relative_to(root)))
            print(f'Checked {len(paths)} manifest entries; {len(changes)} need synchronization.')
            return 1 if changes else 0
        for path, result in changes:
            shared.atomic_write(path, result)
            print('UPDATED ' + str(path.relative_to(root)))
        print(f'Checked {len(paths)} manifest entries; updated {len(changes)}.')
        return 0
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
