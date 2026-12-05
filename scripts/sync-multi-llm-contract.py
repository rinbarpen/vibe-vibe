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
