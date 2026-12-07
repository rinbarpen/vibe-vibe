#!/usr/bin/env python3
"""Send a static site over a dedicated SSH key, or receive/activate it on Linux."""

import argparse
import contextlib
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import uuid

MAX_ARCHIVE = 512 * 1024 * 1024
MAX_FILES = 10_000
REVISION = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"
RELEASE = REVISION + r"-[0-9a-f]{12}"


def copy_bytes(source, target, size):
    digest = hashlib.sha256()
    while size:
        chunk = source.read(min(size, 1024 * 1024))
        if not chunk:
            raise ValueError("truncated site data")
        target.write(chunk)
        digest.update(chunk)
        size -= len(chunk)
    return digest.hexdigest()


def valid_index(root):
    index = root / "index.html"
    if not index.is_file() or index.is_symlink() or not index.stat().st_size:
        raise ValueError("site requires a nonempty index.html at its root")


@contextlib.contextmanager
def site_lock(root):
    import fcntl
    if not root.is_dir():
        raise ValueError("site root must be provisioned on the server first")
    releases = root / "releases"
    releases.mkdir(mode=0o755, exist_ok=True)
    if releases.is_symlink():
        raise ValueError("releases must be a real directory")
    with (root / ".publish.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield releases


def activate(root, releases, name):
    if not re.fullmatch(RELEASE, name):
        raise ValueError("invalid site release ID")
    target = releases / name
    if target.is_symlink() or not target.is_dir():
        raise ValueError("site release does not exist")
    valid_index(target)
    current = root / "current"
    if current.exists() and not current.is_symlink():
        raise ValueError("current must be a managed symlink, not a directory")
    previous = os.readlink(current) if current.is_symlink() else "(none)"
    with tempfile.TemporaryDirectory(dir=root) as temp:
        link = Path(temp) / "current"
        link.symlink_to(f"releases/{name}", target_is_directory=True)
        os.replace(link, current)
    print(f"Active site: {name}; previous: {previous}")


def receive(root, stream):
    match = re.fullmatch(rb"([0-9a-f]{40}|[0-9a-f]{64}) ([1-9][0-9]{0,8}) ([0-9a-f]{64})\n",
                         stream.readline(160))
    if not match:
        raise ValueError("invalid site archive header")
    revision, length, digest = (part.decode("ascii") for part in match.groups())
    length = int(length)
    if length > MAX_ARCHIVE:
        raise ValueError("site archive exceeds 512 MiB")
    # Receive and verify before taking the switch lock or exposing any files.
    with tempfile.TemporaryFile(dir=root) as archive:
        if copy_bytes(stream, archive, length) != digest or stream.read(1):
            raise ValueError("site archive checksum or length differs")
        archive.seek(0)
        with site_lock(root) as releases, tempfile.TemporaryDirectory(dir=releases) as temp:
            staging = Path(temp)
            total = 0
            with tarfile.open(fileobj=archive, mode="r|") as bundle:
                for count, member in enumerate(bundle, 1):
                    parts = member.name.split("/")
                    total += member.size
                    if (count > MAX_FILES or total > MAX_ARCHIVE or member.size < 0
                            or member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE)
                            or any(part in ("", ".", "..", ".git") for part in parts)
                            or "\\" in member.name):
                        raise ValueError("site archive contains an unsupported entry")
                    file = staging.joinpath(*parts)
                    file.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
                    with bundle.extractfile(member) as source, file.open("xb") as output:
                        copy_bytes(source, output, member.size)
                    file.chmod(0o644)
            valid_index(staging)
            name = f"{revision}-{uuid.uuid4().hex[:12]}"
            staging.chmod(0o755)
            staging.rename(releases / name)
            activate(root, releases, name)


def deploy(source, revision):
    if not re.fullmatch(REVISION, revision):
        raise ValueError("site revision must be a full Git commit ID")
    resolved = source.resolve()
    root = Path.cwd()
    if (source.is_symlink() or resolved == root or not resolved.is_relative_to(root)
            or ".git" in resolved.relative_to(root).parts):
        raise ValueError("site output must be a dedicated directory inside the project")
    valid_index(source)
    host, user, port = (os.environ.get(key, "") for key in
                        ("VIBE_SITE_HOST", "VIBE_SITE_USER", "VIBE_SITE_PORT"))
    port = port or "22"
    if not (re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host)
            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", user)
            and port.isascii() and port.isdecimal() and 1 <= int(port) <= 65535):
        raise ValueError("configure a valid SSH host, user and optional port")
    key = os.environ.pop("VIBE_SITE_SSH_KEY", "")
    hosts = os.environ.pop("VIBE_SITE_KNOWN_HOSTS", "")
    if not key.strip() or not hosts.strip():
        raise ValueError("configure the site SSH key and pinned known_hosts entry")
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        identity, known_hosts = temp / "key", temp / "known_hosts"
        identity.touch(mode=0o600)
        identity.write_text(key.rstrip("\n") + "\n", encoding="utf-8")
        known_hosts.write_text(hosts.rstrip("\n") + "\n", encoding="utf-8")
        archive_path = temp / "site.tar"
        files = 0
        with tarfile.open(archive_path, mode="w", format=tarfile.USTAR_FORMAT) as bundle:
            for item in sorted(source.rglob("*")):
                if ".git" in item.relative_to(source).parts or item.is_symlink() or not (item.is_dir() or item.is_file()):
                    raise ValueError("site output must only contain directories and regular files")
                if item.is_file():
                    files += 1
                    if files > MAX_FILES or bundle.offset + item.stat().st_size > MAX_ARCHIVE:
                        raise ValueError("site exceeds archive limits")
                    bundle.add(item, arcname=item.relative_to(source).as_posix(), recursive=False)
        length = archive_path.stat().st_size
        if length > MAX_ARCHIVE:
            raise ValueError("site archive exceeds 512 MiB")
        with archive_path.open("rb") as archive:
            digest = hashlib.sha256()
            for block in iter(lambda: archive.read(1024 * 1024), b""):
                digest.update(block)
            archive.seek(0)
            with tempfile.TemporaryFile() as payload:
                payload.write(f"{revision} {length} {digest.hexdigest()}\n".encode("ascii"))
                shutil.copyfileobj(archive, payload)
                payload.seek(0)
                subprocess.run(
                    ["ssh", "-T", "-F", "/dev/null", "-p", port, "-l", user, "-i", str(identity),
                     "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=yes",
                     "-o", "GlobalKnownHostsFile=/dev/null", "-o", f"UserKnownHostsFile={known_hosts}",
                     "-o", "ConnectTimeout=15", host, "vibe-site-receive"],
                    stdin=payload, check=True, timeout=600,
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sender = commands.add_parser("deploy")
    sender.add_argument("--source", type=Path, required=True)
    sender.add_argument("--revision", required=True)
    for action in ("receive", "activate"):
        command = commands.add_parser(action)
        command.add_argument("--root", type=Path, required=True)
        if action == "activate":
            command.add_argument("--release", required=True)
    args = parser.parse_args()
    try:
        if args.command == "deploy":
            deploy(args.source, args.revision)
        elif args.command == "receive":
            receive(args.root.resolve(), sys.stdin.buffer)
        else:
            with site_lock(args.root.resolve()) as releases:
                activate(args.root.resolve(), releases, args.release)
    except (OSError, ValueError, subprocess.SubprocessError, tarfile.TarError) as exc:
        print(f"gitea-static-site: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
