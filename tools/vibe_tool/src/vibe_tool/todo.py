"""Project-owned task state and offline subagent eligibility. Never launch a host."""
from __future__ import annotations

import json
from pathlib import Path

from .rollback import checked_path
from .transaction import Change

SETTINGS = 'VIBE.settings.json'
TASKS = 'VIBE.todo.json'
MARKER = '<!-- vibe:todo:begin -->'


def _object(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Expected a regular file: {path}')
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise ValueError(f'{path}: {exc}') from exc
    if not isinstance(data, dict):
        raise ValueError(f'{path}: expected a JSON object')
    return data


def depth_limit(root):
    path = root / SETTINGS
    if not path.exists() and not path.is_symlink():
        return 1
    limit = _object(path).get('subagent_max_depth', 1)
    if type(limit) is not int or limit < 0:
        raise ValueError(f'{path}: subagent_max_depth must be a non-negative integer')
    return limit


def seeds(manifest, target):
    """Only opt-in templates seed missing state; existing ledgers stay byte-identical."""
    source = manifest.path / 'VIBE.md'
    if not source.is_file() or MARKER not in source.read_text(encoding='utf-8'):
        return {}
    fresh = {}
    for name in (TASKS, SETTINGS, 'VIBE.md'):
        path = target / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f'Expected a regular project file: {path}')
        if path.exists():
            continue
        if name == SETTINGS:
            data = {'subagent_max_depth': depth_limit(manifest.path.parent.parent)}
        elif name == TASKS:
            data = {'tasks': []}
        else:
            if manifest.name != 'vibe-coding':
                fresh[name] = source.read_text(encoding='utf-8')
            continue
        fresh[name] = json.dumps(data, indent=2) + '\n'
    # A live output ledger is user-owned. Keep the current contract in the
    # generated sidecar instead when the ledger predates task memory.
    ledger = target / 'VIBE.md'
    if (manifest.name != 'vibe-coding' and ledger.is_file()
            and 'vibe:task-memory:v1' not in ledger.read_text(encoding='utf-8')):
        _fallback(manifest, target, source.read_text(encoding='utf-8'), fresh)
    return fresh


def _fallback(manifest, target, text, files):
    name = f'rules/{manifest.name}/VIBE.md'
    path = checked_path(target, name)
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f'Expected a regular file: {path}')
    if not path.exists():
        files[name] = text
        return
    # Refresh only the delimited rules, preserving all other bytes.
    old = path.read_bytes().decode('utf-8')
    end = '<!-- vibe:todo:end -->'
    if old.count(MARKER) != 1 or old.count(end) != 1 or old.index(MARKER) >= old.index(end):
        raise ValueError(f'Unmanaged or damaged fallback rules: {path}')
    rules = text.split(MARKER, 1)[1].split(end, 1)[0]
    if '\r\n' in old:
        rules = rules.replace('\n', '\r\n')
    updated = old.split(MARKER)[0] + MARKER + rules + end + old.split(end)[1]
    if updated != old:
        files[name] = updated


def install_seeds(manifest, target):
    for name, text in seeds(manifest, target).items():
        path = checked_path(target, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():  # init/add never replace existing files
            continue
        with path.open('x', encoding='utf-8') as out:
            out.write(text)


def seed_changes(manifest, target, stage, *, legacy_stage=None):
    """Include seeds in rollback, but not in managed configuration hashes."""
    files = seeds(manifest, target)
    if legacy_stage is not None and 'VIBE.md' in files:
        # Legacy updates never recreate an absent output ledger. Link the
        # generated instructions to the rule file rather than a missing root.
        base = Path('rules') / manifest.name
        fallback = base / 'VIBE.md'
        _fallback(manifest, target, files.pop('VIBE.md'), files)
        for entry in ('AGENTS.md', 'CLAUDE.md', base / 'CONTRACT.md'):
            path = legacy_stage / entry
            if path.is_file() and not path.is_symlink():
                old = path.read_text(encoding='utf-8')
                updated = (old.replace('](../../VIBE.md)', '](VIBE.md)') if path.parent != legacy_stage
                           else old.replace('](VIBE.md)', f']({fallback.as_posix()})'))
                path.write_text(updated, encoding='utf-8')
    for name, text in files.items():
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='')
        yield Change(Path(name), path)


def _label(value):
    return isinstance(value, str) and bool(value.strip())


def _validate(tasks):
    if not isinstance(tasks, list):
        raise ValueError(f'{TASKS}: tasks must be an array')
    by_id = {}
    for task in tasks:
        if not isinstance(task, dict) or not all(_label(task.get(k)) for k in ('id', 'title', 'acceptance')):
            raise ValueError('Each task needs id, title and acceptance')
        key, status = task['id'], task.get('status')
        for field in ('inputs', 'artifacts'):
            paths = task.get(field, [])
            if not isinstance(paths, list) or not all(map(_label, paths)):
                raise ValueError(f'{key}: {field} must be an array of project paths')
        if any(ord(c) < 32 and c not in '\n\t\r' for v in task.values() if isinstance(v, str) for c in v):
            raise ValueError(f'{key}: unexpected control character')
        if key in by_id:
            raise ValueError(f'Duplicate task ID: {key}')
        if status not in ('pending', 'running', 'review', 'blocked', 'done'):
            raise ValueError(f'{key}: invalid status')
        required = {'running': 'owner', 'blocked': 'reason', 'done': 'evidence'}.get(status)
        if required and not _label(task.get(required)):
            raise ValueError(f'{key}: {status} requires {required}')
        deps = task.get('depends_on')
        if not isinstance(deps, list) or not all(map(_label, deps)):
            raise ValueError(f'{key}: depends_on must be an array of IDs')
        if 'parent' in task and not _label(task['parent']):
            raise ValueError(f'{key}: invalid parent ID')
        by_id[key] = task

    # A parent cannot finish until its children finish. Include that relation
    # in cycle detection (e.g. a child waiting for its own parent).
    needs = {key: set(t['depends_on']) for key, t in by_id.items()}
    for key, task in by_id.items():
        parent = task.get('parent')
        if parent:
            if parent not in by_id:
                raise ValueError(f'{key}: unknown parent {parent}')
            needs[parent].add(key)
        for dep in task['depends_on']:
            if dep not in by_id:
                raise ValueError(f'{key}: unknown dependency {dep}')
            if task['status'] in ('running', 'review', 'done') and by_id[dep]['status'] != 'done':
                raise ValueError(f'{key}: unfinished dependency {dep}')
    for key, deps in needs.items():
        if by_id[key]['status'] == 'done' and any(by_id[d]['status'] != 'done' for d in deps):
            raise ValueError(f'{key}: unfinished child')
    while needs:
        free = {key for key, deps in needs.items() if not deps}
        if not free:
            raise ValueError('Task dependency cycle: ' + ', '.join(needs))
        needs = {key: deps - free for key, deps in needs.items() if key not in free}
    return by_id


def plan(root, parent=None):
    limit = depth_limit(root)
    return task_plan(_object(root / TASKS), limit, parent)


def task_plan(data, limit, parent=None):
    tasks = data.get('tasks')
    by_id = _validate(tasks)
    depth, cursor = 0, parent
    while cursor is not None:
        if cursor not in by_id or by_id[cursor]['status'] != 'running':
            raise ValueError(f'Expected a running parent: {cursor}')
        depth += 1
        cursor = by_id[cursor].get('parent')
    ready = [key for key, task in by_id.items()
             if task.get('parent') == parent and task['status'] == 'pending'
             and all(by_id[dep]['status'] == 'done' for dep in task['depends_on'])]
    return dict(depth=depth, subagent_max_depth=limit, ready=ready,
                complete=bool(tasks) and all(t['status'] == 'done' for t in tasks),
                candidates=ready if depth < limit else [], tasks=tasks)


def show(args):
    result = plan(args.target, args.parent)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Subagent depth: {result['depth']}/{result['subagent_max_depth']}")
        for task in result['tasks']:
            print(f"[{task['status']}] {task['id']} {task['title']} — {task['acceptance']}")
        print('Ready:', ', '.join(result['ready']) or '-')
        print('Delegation candidates:', ', '.join(result['candidates']) or '-')
        if args.check:
            print('Checklist:', 'complete' if result['complete'] else 'empty or incomplete')
    return 1 if args.check and not result['complete'] else 0
