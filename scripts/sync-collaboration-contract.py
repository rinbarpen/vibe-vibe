#!/usr/bin/env python3
"""Synchronize the common contract into self-contained manifest entrypoints."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import stat
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'tools/vibe_tool/src'))
from vibe_tool.discovery import discover_manifests  # noqa: E402

BEGIN = '<!-- vibe:collaboration-contract:begin -->'
END = '<!-- vibe:collaboration-contract:end -->'
INTRO = ('## GPT 模型协作约定\n\n'
         '以下约定的模型适用范围见正文；业务专属流程及已约定的高影响决策门继续适用。\n\n')


def targets(root: Path) -> list[Path]:
    files = [root / name for name in ('AGENTS.md', 'CLAUDE.md') if (root / name).is_file()]
    for manifest in discover_manifests(root / 'manifests'):
        for name in ('AGENTS.md', 'CLAUDE.md', 'PROJECT_RULES.md'):
            path = manifest.path / name
            if not path.is_file():
                continue
            # On Windows Git may materialize the two tracked symlinks as
            # files containing their target name rather than actual links.
            if (manifest.name == 'vibe-coding' and name in ('AGENTS.md', 'CLAUDE.md')
                    and not path.is_symlink() and path.read_text(encoding='utf-8').strip() == 'MANIFEST.md'):
                continue
            files.append(path)
        # The vibe-coding installers use MANIFEST.md as the generated root entry.
        if manifest.name == 'vibe-coding':
            source = manifest.path / 'MANIFEST.md'
            if not source.is_file():
                raise ValueError('vibe-coding installer source MANIFEST.md is missing')
            files.append(source)
    # Several entries may be symlinks to one canonical file. Preserve those
    # links and update the in-repository target only once.
    unique = []
    seen = set()
    for path in files:
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root):
            raise ValueError(f'{path}: entry points outside the repository')
        if resolved not in seen:
            unique.append(resolved)
            seen.add(resolved)
    return unique


def updated(original: str, block: str, name: str) -> str:
    newline = '\r\n' if '\r\n' in original else '\n'
    block = block.replace('\n', newline)
    begins, ends = original.count(BEGIN), original.count(END)
    if begins != ends or begins > 1:
        raise ValueError(f'{name}: malformed collaboration contract markers')
    if begins:
        start, end = original.index(BEGIN), original.index(END)
        if end < start:
            raise ValueError(f'{name}: reversed collaboration contract markers')
        return original[:start] + block + original[end + len(END):]
    return original + (newline if original.endswith('\n') else newline * 2) + block + newline


def atomic_write(path: Path, text: str) -> None:
    if path.is_symlink():
        raise ValueError(f'{path}: refusing to replace symlink')
    mode = stat.S_IMODE(path.stat().st_mode)
    fd, temp = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as out:
            out.write(text)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=REPO)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--check', action='store_true', help='report drift without writing')
    group.add_argument('--write', action='store_true', help='update marked blocks')
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        contract = (root / 'docs/collaboration-contract.md').read_text(encoding='utf-8').strip()
        if not contract or BEGIN in contract or END in contract:
            raise ValueError('Canonical contract is empty or contains reserved markers')
        block = BEGIN + '\n' + INTRO + contract + '\n' + END
        changes = []
        paths = targets(root)
        for path in paths:
            with path.open(encoding='utf-8', newline='') as source:
                original = source.read()
            result = updated(original, block, str(path.relative_to(root)))
            if original != result:
                changes.append((path, result))
        if args.check:
            for path, _ in changes:
                print('DRIFT ' + str(path.relative_to(root)))
            print(f'Checked {len(paths)} entries; {len(changes)} need synchronization.')
            return 1 if changes else 0
        for path, result in changes:
            atomic_write(path, result)
            print('UPDATED ' + str(path.relative_to(root)))
        print(f'Checked {len(paths)} entries; updated {len(changes)}.')
        return 0
    except (OSError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
