"""Local per-document snapshots. Only save/restore write to disk."""
import argparse
import difflib
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data, expected=None):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        if expected is None:
            if path.exists():
                raise ValueError('版本已存在')
        else:
            temp.chmod(path.stat().st_mode)
            if path.is_symlink() or digest(path.read_bytes()) != expected:
                raise ValueError('工作稿已变化，停止覆盖')
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def history(folder):
    rows = []
    for path in folder.glob('v*.json'):
        if path.is_symlink() or not re.fullmatch(r'v[1-9]\d*\.\d+', path.stem):
            raise ValueError('版本文件名异常')
        row = json.loads(path.read_text(encoding='utf8'))
        if row['version'] != path.stem or digest(row['text'].encode()) != row['sha256']:
            raise ValueError(f'快照校验失败：{path.stem}')
        rows.append(row)
    return sorted(rows, key=lambda r: tuple(map(int, r['version'][1:].split('.'))))


def save(folder, rows, data, note, major=False):
    if rows and rows[-1]['sha256'] == digest(data):
        print('未变化', rows[-1]['version'])
        return
    a, b = map(int, rows[-1]['version'][1:].split('.')) if rows else (0, 0)
    version = f'v{a+1}.0' if major or not rows else f'v{a}.{b+1}'
    record = dict(version=version, note=note, time=datetime.now(timezone.utc).isoformat(),
                  sha256=digest(data), text=data.decode('utf8'))
    atomic(folder / (version + '.json'), json.dumps(record, ensure_ascii=False, indent=2).encode())
    rows.append(record)
    print(version, note)


def run(args):
    root = args.root.resolve()
    rel = Path(args.document)
    doc = root / rel
    folder = root / 'versions' / rel
    if (rel.is_absolute() or '..' in rel.parts or rel.suffix.lower() != '.md'
            or rel.parts[0].lower() in ('versions', 'views') or doc.resolve() != doc
            or folder.resolve() != folder):
        raise ValueError('只接受产品目录内、不经过链接的 Markdown 工作稿')
    if args.action in ('save', 'restore'):
        if not args.note.strip():
            raise ValueError('请说明变更原因')
        folder.mkdir(parents=True, exist_ok=True)
        lock = folder / '.lock'
        with lock.open('x'):
            pass
        try:
            rows = history(folder)
            data = doc.read_bytes()
            if args.expected and digest(data) != args.expected:
                raise ValueError('工作稿已变化，请重新比较')
            if args.action == 'save':
                save(folder, rows, data, args.note, args.major)
                return
            target = next((r for r in rows if r['version'] == args.version), None)
            if not target:
                raise ValueError('找不到指定版本')
            new = target['text'].encode()
            if data == new:
                print('与目标相同，无需恢复')
                return
            save(folder, rows, data, '保护恢复前工作稿')
            atomic(doc, new, digest(data))
            save(folder, rows, new, '恢复自 ' + args.version + '：' + args.note)
        finally:
            lock.unlink()
        return

    rows = history(folder)
    if args.action == 'list':
        for row in rows:
            print(row['version'], row['time'], row['note'])
        current = digest(doc.read_bytes()) if doc.exists() else 'missing'
        print('current', current, '已保存' if rows and rows[-1]['sha256'] == current else '未入库')
        return

    def read(version):
        if version == 'current':
            return doc.read_bytes().decode()
        for row in rows:
            if row['version'] == version:
                return row['text']
        raise ValueError('找不到版本：' + version)

    if args.action == 'show':
        print(read(args.version), end='')
    else:
        print('\n'.join(difflib.unified_diff(read(args.before).splitlines(), read(args.after).splitlines(),
                                               args.before, args.after, lineterm='')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('product'))
    sub = parser.add_subparsers(dest='action', required=True)
    for action in ('list', 'save', 'show', 'diff', 'restore'):
        cmd = sub.add_parser(action)
        cmd.add_argument('document')
        if action in ('show', 'restore'):
            cmd.add_argument('version')
        if action in ('save', 'restore'):
            cmd.add_argument('--note', required=True)
            cmd.add_argument('--expected')
        if action == 'save':
            cmd.add_argument('--major', action='store_true')
        if action == 'diff':
            cmd.add_argument('before')
            cmd.add_argument('after')
    try:
        run(parser.parse_args())
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
