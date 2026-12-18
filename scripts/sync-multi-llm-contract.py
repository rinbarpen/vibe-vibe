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
REQUEST = ('先读 [VIBE.md](VIBE.md) 中的 To-Do List 规则{fallback}。'
           '启动、压缩后或续接先运行 `vibe todo resume`，每次变更保存 `vibe todo checkpoint` 并重绘任务图。按任务 ID 维护 `VIBE.todo.json`，逐项验收留证。'
           '请使用 subagents 执行就绪项。每批读取 `VIBE.settings.json` 的 `subagent_max_depth`（默认 1，主代理为 0）。'
           '仅在当前层小于上限、宿主和预算允许且有多个独立项时，同批启动至少两个子代理，不等用户再次指定。'
           '子代理只在分配范围内按下一层深度执行；达上限则自行完成。保留业务审批，未完成项继续推进或明确阻塞。')
SKILLS = ('z-writing', '3d-modeling-studio', 'office', 'omnisheet', 'omnippt',
          'unity-game-development/unity-game-production/unity-game-modeling')
TODO_BEGIN = '<!-- vibe:todo:begin -->'
TODO_END = '<!-- vibe:todo:end -->'


def sync_todo(text, rules, path):
    nl = '\r\n' if '\r\n' in text else '\n'
    block = nl.join([TODO_BEGIN, rules.replace('\n', nl), TODO_END])
    if TODO_BEGIN not in text and TODO_END not in text:
        title, sep, rest = text.partition(nl)
        return title + nl * 2 + block + nl + (rest if sep else '')
    if (text.count(TODO_BEGIN) != 1 or text.count(TODO_END) != 1
            or text.index(TODO_END) < text.index(TODO_BEGIN)):
        raise ValueError(f'{path}: malformed To-Do markers')
    return text[:text.index(TODO_BEGIN)] + block + text[text.index(TODO_END) + len(TODO_END):]


def sync_dispatch(text, name):
    """Refresh only the common request, leaving the manifest's role assignments intact."""
    markers = (DISPATCH, ROLES, END)
    if not any(marker in text for marker in markers):
        return text
    if (any(text.count(marker) != 1 for marker in markers)
            or not text.index(DISPATCH) < text.index(ROLES) < text.index(END)):
        raise ValueError(f'{name}: malformed dispatch markers')
    nl = '\r\n' if '\r\n' in text else '\n'
    manifest = name.parent.name
    fallback = '' if manifest == 'vibe-coding' else f'，旧账本缺恢复规则时读 `rules/{manifest}/VIBE.md`'
    request = REQUEST.format(fallback=fallback)
    return text[:text.index(DISPATCH) + len(DISPATCH)] + nl + request + nl * 2 + text[text.index(ROLES):]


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
        todo = root / 'docs/todo-contract.md'
        ledgers = set()
        if todo.is_file():
            rules = todo.read_text(encoding='utf-8').strip()
            if not rules or TODO_BEGIN in rules or TODO_END in rules:
                raise ValueError('Invalid canonical To-Do contract')
            ledgers = {p.parent / 'VIBE.md' for p in paths}
            for skill in SKILLS:
                folder = root / 'mine' / skill
                if (folder / 'SKILL.md').is_file():
                    ledgers.add(folder / 'VIBE.md')
        changes = []
        for path in sorted(set(paths) | ledgers):
            if path.is_symlink():
                raise ValueError(f'Unexpected symlink: {path}')
            with path.open(encoding='utf-8', newline='') as source:
                original = source.read()
            result = original
            if path in paths:
                result = shared.updated(original, block, str(path.relative_to(root)))
                result = sync_dispatch(result, path.relative_to(root))
            if path in ledgers:
                result = sync_todo(result, rules, path.relative_to(root))
            if original != result:
                changes.append((path, result))
        if args.check:
            for path, _ in changes:
                print('DRIFT ' + str(path.relative_to(root)))
            print(f'Checked {len(paths)} manifest entries and {len(ledgers)} VIBE files; {len(changes)} need synchronization.')
            return 1 if changes else 0
        for path, result in changes:
            shared.atomic_write(path, result)
            print('UPDATED ' + str(path.relative_to(root)))
        print(f'Checked {len(paths)} manifest entries and {len(ledgers)} VIBE files; updated {len(changes)}.')
        return 0
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
