"""Offline task projections, append-only checkpoint index and restart checks."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from . import todo, todo_graph
from .projects import _lock
from .rollback import checked_path

LOG = 'history/events.jsonl'
HEADER = '<!-- vibe:generated from VIBE.todo.json -->\n'
ACTIONS = ('tree', 'graph', 'status', 'history', 'show', 'checkpoint', 'resume', 'verify', 'stale', 'watch')


def configure(subs):
    p = subs.add_parser('todo', help='Inspect tasks, draw graphs and checkpoint progress')
    p.add_argument('action', nargs='?', help='Project path or ' + ', '.join(ACTIONS))
    p.add_argument('item', nargs='?', help='Task ID for show; otherwise project directory')
    p.add_argument('--root', type=Path, help='Project directory (default: current directory)')
    scope = p.add_mutually_exclusive_group()
    scope.add_argument('--parent', help='Running task ID for the current subagent')
    scope.add_argument('--check', action='store_true', help='Require completion, or check graph drift')
    p.add_argument('--json', action='store_true')
    p.add_argument('--format', choices=('svg', 'mmd', 'mermaid', 'both'), default='both')
    p.add_argument('--note', default='', help='Checkpoint or handoff note')
    p.add_argument('--hours', default=24, type=int, help='Stale running task threshold')
    p.add_argument('--interval', default=2, type=int, help='Watch polling interval in seconds')
    p.set_defaults(func=run)


def _file(root, name):
    path = checked_path(root, Path('.vibe') / name)
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f'Expected regular file: {path}')
    return path


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(text.encode('utf-8'))
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _graphs(tasks, fmt='both'):
    result = {}
    if fmt in ('svg', 'both'):
        result['graph/tasks.svg'] = todo_graph.svg(tasks)
    if fmt != 'svg':
        result['graph/tasks.mmd'] = todo_graph.mermaid(tasks)
    return result


def _slug(key):
    # Portable, case-insensitive filesystems included. Never use arbitrary IDs as paths.
    if re.fullmatch(r'T[0-9]+(?:[._-][0-9]+)*', key) and len(key) < 80:
        return key
    return 'id-' + hashlib.sha256(key.encode()).hexdigest()[:24]


def _describe(record, fields):
    return '\n'.join(f'- {k}: {record[k]}' for k in fields if k in record)


def _views(data, note):
    tasks = data['tasks']
    views = _graphs(tasks)
    plan = '\n'.join('- ' + todo_graph.label(t) for t in tasks)
    pending = '\n'.join('- ' + todo_graph.label(t) + ' ' + str(t.get('next', ''))
                        for t in tasks if t['status'] != 'done')
    docs = {
        'context': _describe(data, ('goal', 'constraints', 'context', 'budget')),
        'decisions': _describe(data, ('decisions',)),
        'progress': plan,
        'handover': f"{note}\n{data.get('next', '')}\n{pending}",
    }
    for t in tasks:
        folder = 'tasks/' + _slug(t['id']) + '/'
        for name, fields in (
                ('task', ('id', 'title', 'parent', 'depends_on', 'acceptance', 'scope')),
                ('context', ('context', 'inputs', 'baseline', 'constraints', 'budget', 'decisions')),
                ('progress', ('status', 'owner', 'agent_id', 'progress', 'reason', 'next', 'updated_at')),
                ('result', ('artifacts', 'evidence', 'result', 'review'))):
            docs[folder + name] = _describe(t, fields)
    for name, body in docs.items():
        views[name + '.md'] = HEADER + '# ' + name + '\n\n' + body + '\n'
    return views


def _changed(root, views):
    changes = {}
    for name, text in views.items():
        path = _file(root, name)
        if path.exists():
            old = path.read_text(encoding='utf-8')
            if old == text:
                continue
            if name.endswith('.md') and not old.startswith(HEADER):
                raise ValueError(f'Unmanaged project notes: {path}')
        changes[path] = text
    return changes


def _digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def _files(root, tasks):
    """Fingerprint only explicitly declared project files, never external paths."""
    hashes, issues = {}, []
    for t in tasks:
        for name in t.get('inputs', []) + t.get('artifacts', []):
            path = checked_path(root, name)
            if path.is_relative_to(root / '.vibe'):
                raise ValueError(f'Use a business file, not a generated task view: {name}')
            if path.is_symlink() or not path.is_file():
                issues.append(f"{t['id']}: missing or not a regular file: {name}")
            elif name not in hashes:
                hashes[name] = _digest(path)
    return hashes, issues


def _git(root):
    if not (root / '.git').exists():
        return {}

    def read(*args):
        result = subprocess.run(['git', '--no-optional-locks', '-C', str(root), *args],
                                capture_output=True, encoding='utf-8', errors='replace')
        return result.stdout.strip() if not result.returncode else None
    return {'head': read('rev-parse', '--verify', 'HEAD'),
            'status': read('status', '--short', '--ignore-submodules', '--', '.', ':(exclude).vibe')}


def _history(root):
    path = _file(root, LOG)
    if not path.exists():
        return []
    events = []
    with path.open(encoding='utf-8') as stream:
        for n, line in enumerate(stream, 1):
            event = json.loads(line)
            if (not isinstance(event, dict) or event.get('seq') != n
                    or not isinstance(event.get('sha256'), str) or not line.endswith('\n')):
                raise ValueError(f'Invalid {LOG} at line {n}')
            events.append(event)
    return events


def _snapshot(root, event):
    path = _file(root, f"checkpoints/checkpoint-{event['seq']:06d}.json")
    if _digest(path) != event['sha256']:
        raise ValueError(f'Checkpoint digest mismatch: {path}')
    return todo._object(path)


def _stamp(value):
    if not isinstance(value, str):
        raise ValueError('Expected ISO 8601 timestamp')
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('updated_at needs a UTC offset')
    return dt


def _diff(old, new):
    before = {t['id']: t for t in old}
    after = {t['id']: t for t in new}
    return [key for key in sorted(before.keys() | after.keys()) if before.get(key) != after.get(key)]


def checkpoint(root, note='', automatic=False):
    with _lock(_file(root, LOG)):
        data = todo._object(root / todo.TASKS)
        limit = todo.depth_limit(root)
        tasks = todo.task_plan(data, limit)['tasks']
        events = _history(root)
        prior = _snapshot(root, events[-1]) if events else {}
        old = prior.get('data', {}).get('tasks', [])
        changed = _diff(old, tasks)
        previous = {t['id']: t for t in old}
        removed = previous.keys() - {t['id'] for t in tasks}
        if removed:
            raise ValueError('Recover missing task IDs before checkpoint: ' + ', '.join(sorted(removed)))
        if automatic and data == prior.get('data') and limit == prior.get('limit'):
            return None
        hashes, issues = _files(root, tasks)
        # Never silently bless a changed input or output of a still-accepted task.
        issues.extend(_drift(prior, hashes, tasks))
        if issues:
            raise ValueError('; '.join(issues))
        now = datetime.now(timezone.utc).isoformat()
        seen = {t['id']: t.get('updated_at') or (now if t['id'] in changed else prior['seen'][t['id']])
                for t in tasks}
        for stamp in seen.values():
            _stamp(stamp)
        seq = len(events) + 1
        snapshot = dict(data=data, limit=limit, at=now, seen=seen, files=hashes, git=_git(root), note=note)
        path = _file(root, f'checkpoints/checkpoint-{seq:06d}.json')
        views = _changed(root, _views(data, note))
        if path.exists():
            raise ValueError(f'Unindexed checkpoint; inspect before retrying: {path}')
        if todo._object(root / todo.TASKS) != data:
            raise ValueError('Task file changed during checkpoint; retry')
        _write(path, json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n')
        transitions = [dict(id=t['id'], before=previous.get(t['id'], {}).get('status'),
                            after=t['status'], owner=t.get('owner'), agent_id=t.get('agent_id'))
                       for t in tasks if t['id'] in changed]
        event = dict(seq=seq, at=now, changed=changed, transitions=transitions, note=note, sha256=_digest(path))
        with _file(root, LOG).open('a', encoding='utf-8', newline='\n') as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        for dest, text in views.items():
            _write(dest, text)
        return event


def _drift(prior, hashes, tasks):
    previous = {t['id']: t for t in prior.get('data', {}).get('tasks', [])}
    issues = []
    for t in tasks:
        if t['status'] != 'done' or previous.get(t['id'], {}).get('status') != 'done':
            continue
        old = previous[t['id']]
        if any(set(t.get(k, [])) != set(old.get(k, [])) for k in ('inputs', 'artifacts')):
            issues.append(f"{t['id']}: changed file set; reopen and recheck")
        for name in t.get('inputs', []) + t.get('artifacts', []):
            if name in prior['files'] and prior['files'][name] != hashes.get(name):
                issues.append(f"{t['id']}: changed {name}; reopen and recheck")
    return issues


def _inspect(root, action, hours):
    events = _history(root)
    prior = _snapshot(root, events[-1]) if events else {}
    issues = []
    limit = todo.depth_limit(root)
    try:
        data = todo._object(root / todo.TASKS)
        plan = todo.task_plan(data, limit)
        if prior and not plan['tasks'] and prior['data']['tasks']:
            raise ValueError('Unexpected empty task list')
    except (ValueError, FileNotFoundError) as exc:
        if not prior or action != 'resume':
            raise
        issues.append(f'{exc}; showing checkpoint only. Reconcile before dispatch.')
        data = prior['data']
        plan = todo.task_plan(data, limit)
    tasks = plan['tasks']
    now = datetime.now(timezone.utc)
    stale = []
    changed = _diff(prior.get('data', {}).get('tasks', []), tasks)
    for t in tasks:
        if t['status'] == 'running':
            stamp = t.get('updated_at') or (prior.get('seen', {}).get(t['id']) if t['id'] not in changed else None)
            if not stamp or (now - _stamp(stamp)).total_seconds() >= hours * 3600:
                stale.append(dict(id=t['id'], owner=t['owner'], last_update=stamp))
    if action == 'stale':
        return {'stale': stale}
    git = _git(root)
    hashes, missing = _files(root, tasks)
    issues.extend(missing)
    if prior:
        if prior['data'] != data or prior['limit'] != limit:
            issues.append('Uncheckpointed task or depth changes')
        if prior['git'].get('head') != git.get('head'):
            issues.append('Git HEAD changed; review the current baseline')
        for name, digest in prior['files'].items():
            if name in hashes and hashes[name] != digest:
                issues.append('Changed file: ' + name)
        views = _changed(root, _views(data, prior['note']))
        if views:
            issues.append('Outdated views: ' + ', '.join(p.relative_to(root).as_posix() for p in views))
    elif tasks:
        issues.append('No checkpoint yet')
    if action == 'verify':
        for event in events[:-1]:
            _snapshot(root, event)
        if not tasks:
            issues.append('Empty task list')
        for t in tasks:
            if t['status'] == 'done' and not t.get('artifacts'):
                issues.append(f"{t['id']}: no artifacts to verify; review evidence manually")
    if issues:
        plan['candidates'] = []
        plan['complete'] = False
    return {**plan, 'issues': issues, 'stale': stale, 'git': git,
            'checkpoint_git': prior.get('git'),
            'project': {k: v for k, v in data.items() if k != 'tasks'},
            'last_checkpoint': events[-1] if events else None,
            'reconcile_running': [t['id'] for t in tasks if t['status'] == 'running']}


def _emit(value, as_json):
    if as_json:
        print(json.dumps(value, ensure_ascii=False, indent=2))
    elif isinstance(value, list):
        for record in value:
            print(json.dumps(record, ensure_ascii=False))
    else:
        for key, val in value.items():
            if key == 'tasks':
                for t in val:
                    print(todo_graph.label(t))
                    print(_describe(t, ('acceptance', 'depends_on', 'parent', 'context', 'scope', 'inputs',
                                        'agent_id', 'progress', 'next', 'artifacts', 'evidence')))
            else:
                print(key + ':', json.dumps(val, ensure_ascii=False))


def run(args):
    action = args.action
    if action not in ACTIONS:
        if args.item or (action and args.root):
            raise ValueError('Expected one project path')
        args.target = args.root or Path(action or '.')
        return todo.show(args)
    if args.hours < 0 or args.interval < 1:
        raise ValueError('hours must be non-negative and interval positive')
    if args.parent and action != 'status':
        raise ValueError('--parent is for task status')
    if args.check and action not in ('status', 'graph'):
        raise ValueError('--check is for task status or graph drift')
    if action != 'show' and args.root and args.item:
        raise ValueError('Expected one project path')
    root = args.root or Path('.' if action == 'show' else args.item or '.')
    if not root.is_dir():
        raise ValueError(f'Expected project directory: {root}')
    if action == 'status':
        args.target = root
        return todo.show(args)
    if action == 'checkpoint':
        _emit(checkpoint(root, args.note), args.json)
    elif action == 'watch':
        last = None
        try:
            while True:
                key = (_digest(_file_input(root)), todo.depth_limit(root))
                if key != last:
                    event = checkpoint(root, args.note, automatic=True)
                    if event:
                        _emit(event, args.json)
                    last = key
                time.sleep(args.interval)
        except KeyboardInterrupt:
            return 0
    elif action == 'history':
        _emit(_history(root), args.json)
    elif action in ('resume', 'verify', 'stale'):
        result = _inspect(root, action, args.hours)
        _emit(result, args.json)
        return int(bool(result.get('issues') or (action == 'stale' and result['stale'])))
    elif action == 'graph':
        if args.check:
            changes = _changed(root, _graphs(todo.plan(root)['tasks'], args.format))
        else:
            with _lock(_file(root, LOG)):
                changes = _changed(root, _graphs(todo.plan(root)['tasks'], args.format))
                for path, text in changes.items():
                    _write(path, text)
        _emit({'drift' if args.check else 'updated': [str(p) for p in changes]}, args.json)
        return int(args.check and bool(changes))
    else:
        tasks = todo.plan(root)['tasks']
        if action == 'show':
            task = next((t for t in tasks if t['id'] == args.item), None)
            if not task:
                raise ValueError('Expected an existing task ID')
            _emit(task, args.json)
        elif args.json:
            _emit([dict(depth=d, task=t) for d, t in todo_graph.tree(tasks)], True)
        else:
            for depth, task in todo_graph.tree(tasks):
                deps = ', '.join(task['depends_on'])
                print('  ' * depth + todo_graph.label(task) + (' ← ' + deps if deps else ''))
    return 0


def _file_input(root):
    path = root / todo.TASKS
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Expected a regular task file: {path}')
    return path
