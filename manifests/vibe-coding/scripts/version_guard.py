#!/usr/bin/env python3
"""Host-independent VERSION, changelog, tag, and release-note checks."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

SEMVER = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
HEADING = re.compile(r"^## \[([^\]]+)\](?:\s+-\s+\d{4}-\d{2}-\d{2})?\s*$")
SECTION = re.compile(r"^### (Added|Changed|Deprecated|Removed|Fixed|Security)\s*$")
PLACEHOLDER = re.compile(r"^(?:TODO|TBD|\.\.\.|待填写|示例|新功能描述|功能变更描述|Bug 修复描述|安全修复描述)(?:\b|\s|$)", re.IGNORECASE)


class GuardError(Exception):
    """A release precondition failed."""


def version(root: Path) -> str:
    path = root / "VERSION"
    if not path.is_file():
        raise GuardError("VERSION is missing")
    value = path.read_text(encoding="utf-8").strip()
    if not SEMVER.fullmatch(value):
        raise GuardError(f"VERSION must contain one SemVer value without v: {value!r}")
    for part in (SEMVER.fullmatch(value).group(4) or "").split("."):
        if part.isdigit() and len(part) > 1 and part.startswith("0"):
            raise GuardError("numeric prerelease identifiers cannot have leading zeroes")
    return value


def metadata_versions(root: Path) -> dict[str, str]:
    found: dict[str, str] = {}
    package = root / "package.json"
    if package.is_file():
        try:
            value = json.loads(package.read_text(encoding="utf-8")).get("version")
        except (ValueError, OSError) as exc:
            raise GuardError(f"package.json is invalid: {exc}") from exc
        if isinstance(value, str):
            found["package.json"] = value
    for name, sections in (
        ("pyproject.toml", ("project", "tool.poetry")),
        ("Cargo.toml", ("package", "workspace.package")),
    ):
        path = root / name
        if not path.is_file():
            continue
        active: str | None = None
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("["):
                section = stripped.strip("[]")
                active = section if section in sections else None
            elif active:
                match = re.match(r'^version\s*=\s*["\']([^"\']+)["\']', stripped)
                if match:
                    found[f"{name}[{active}]"] = match.group(1)
                    active = None
    pom = root / "pom.xml"
    if pom.is_file():
        try:
            xml_root = ET.parse(pom).getroot()
        except ET.ParseError as exc:
            raise GuardError(f"pom.xml is invalid: {exc}") from exc
        namespace = xml_root.tag.partition("}")[0] + "}" if "}" in xml_root.tag else ""
        element = xml_root.find(f"{namespace}version")
        if element is not None and element.text and not element.text.strip().startswith("${"):
            found["pom.xml"] = element.text.strip()
    return found


def changelog_sections(root: Path) -> dict[str, list[str]]:
    path = root / "CHANGELOG.md"
    if not path.is_file():
        raise GuardError("CHANGELOG.md is missing")
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            match = HEADING.fullmatch(line)
            if not match:
                current = None
                continue
            current = match.group(1)
            if current in sections:
                raise GuardError(f"duplicate CHANGELOG heading: {current}")
            sections[current] = [line]
        elif current is not None:
            sections[current].append(line)
    return sections


def release_section(root: Path, value: str) -> str:
    lines = changelog_sections(root).get(value)
    if not lines:
        raise GuardError(f"CHANGELOG.md lacks [{value}] section")
    category = False
    meaningful = False
    for line in lines[1:]:
        if line.startswith("### "):
            category = bool(SECTION.fullmatch(line))
        elif category and re.match(r"^\s*[-*] \S", line):
            item = re.sub(r"^\s*[-*] ", "", line).strip()
            if item and not PLACEHOLDER.match(item):
                meaningful = True
    if not meaningful:
        raise GuardError(f"CHANGELOG.md [{value}] needs a substantive categorized bullet")
    return "\n".join(lines).strip() + "\n"


def git_show(root: Path, ref: str, path: str) -> str | None:
    result = subprocess.run(
        ["git", "show", f"{ref}:{path}"], cwd=root, text=True, capture_output=True, check=False
    )
    return result.stdout if result.returncode == 0 else None


def check(root: Path, base_ref: str | None, tag: str | None) -> str:
    value = version(root)
    for name, actual in metadata_versions(root).items():
        if actual != value:
            raise GuardError(f"{name} version {actual!r} differs from VERSION {value!r}")
    changelog_sections(root)
    if base_ref:
        valid_ref = subprocess.run(
            ["git", "rev-parse", "--verify", f"{base_ref}^{{commit}}"],
            cwd=root, capture_output=True, check=False,
        )
        if valid_ref.returncode:
            raise GuardError(f"Git base ref does not exist: {base_ref}")
        old = git_show(root, base_ref, "VERSION")
        if old is not None and old.strip() != value:
            old_changelog = git_show(root, base_ref, "CHANGELOG.md") or ""
            if (root / "CHANGELOG.md").read_text(encoding="utf-8") == old_changelog:
                raise GuardError("VERSION changed without a CHANGELOG.md change")
            if re.search(rf"^## \[{re.escape(value)}\](?:\s|$)", old_changelog, re.MULTILINE):
                raise GuardError(f"[{value}] CHANGELOG section must be added with this version bump")
            release_section(root, value)
    if tag:
        if tag != f"v{value}":
            raise GuardError(f"tag {tag!r} differs from v{value}")
        release_section(root, value)
    return value


def publish_gitee(root: Path, tag: str, owner: str, repo: str, api_base: str) -> None:
    value = check(root, None, tag)
    token = os.environ.get("GITEE_TOKEN", "")
    if not token:
        raise GuardError("GITEE_TOKEN is missing")
    body = release_section(root, value)
    url = f"{api_base.rstrip('/')}/repos/{urllib.parse.quote(owner, safe='')}/{urllib.parse.quote(repo, safe='')}/releases"
    data = urllib.parse.urlencode({"access_token": token, "tag_name": tag, "name": tag, "body": body}).encode()
    request = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
            if not isinstance(result, dict) or not result.get("id"):
                raise GuardError("Gitee release API returned no release id")
    except urllib.error.HTTPError as exc:
        raise GuardError(f"Gitee release API returned HTTP {exc.code}") from exc
    for artifact in sorted((root / "dist").glob("*")) if (root / "dist").is_dir() else []:
        if not artifact.is_file():
            continue
        boundary = uuid.uuid4().hex
        body_bytes = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"access_token\"\r\n\r\n{token}\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{artifact.name}\"\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n"
        ).encode() + artifact.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        upload = urllib.request.Request(
            f"{url}/{result['id']}/attach_files", data=body_bytes, method="POST",
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        try:
            with urllib.request.urlopen(upload, timeout=60) as response:
                response.read()
        except urllib.error.HTTPError as exc:
            raise GuardError(f"Gitee asset upload returned HTTP {exc.code}") from exc
    print(f"Created Gitee release {tag}")


def publish_gitlab(root: Path, tag: str, project_id: str, api_base: str, project_url: str) -> None:
    value = check(root, None, tag)
    token = os.environ.get("CI_JOB_TOKEN", "")
    if not token:
        raise GuardError("CI_JOB_TOKEN is missing")
    payload: dict[str, object] = {"tag_name": tag, "name": tag, "description": release_section(root, value)}
    if project_url and (root / "dist").is_dir() and any((root / "dist").iterdir()):
        payload["assets"] = {"links": [{
            "name": "Build artifacts",
            "url": f"{project_url.rstrip('/')}/-/jobs/artifacts/{tag}/download?job=build",
            "link_type": "package",
        }]}
    url = f"{api_base.rstrip('/')}/projects/{urllib.parse.quote(project_id, safe='')}/releases"
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", "JOB-TOKEN": token},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status not in (200, 201):
                raise GuardError(f"GitLab release API returned HTTP {response.status}")
    except urllib.error.HTTPError as exc:
        raise GuardError(f"GitLab release API returned HTTP {exc.code}") from exc
    print(f"Created GitLab release {tag}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # A self-hosted server is a configured origin, not permission to send
        # its job token to wherever a redirect points.
        return None


def publish_gitea(root: Path, tag: str, repository: str, api_base: str) -> None:
    if not tag:
        raise GuardError("Gitea publishing requires a version tag")
    value = check(root, None, tag)
    tag_ref = f"refs/tags/{tag}"
    refs = subprocess.run(
        ["git", "rev-parse", "--revs-only", tag_ref, f"{tag_ref}^{{commit}}", "HEAD"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    identities = refs.stdout.splitlines()
    if refs.returncode or len(identities) != 3:
        raise GuardError("Gitea release requires a local version tag and a checked-out commit")
    tag_id, sha, head = identities
    if sha != head:
        raise GuardError("Gitea release tag does not reference the checked-out commit")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) or any(
        part in (".", "..") for part in repository.split("/")
    ):
        raise GuardError("Gitea repository must use owner/repo")
    base = api_base.rstrip("/")
    try:
        parsed = urllib.parse.urlsplit(base)
        valid_base = (
            parsed.scheme in {"https", "http"} and parsed.hostname and parsed.username is None
            and not parsed.query and not parsed.fragment and parsed.path.endswith("/api/v1")
        )
    except ValueError:
        valid_base = False
    if not valid_base:
        raise GuardError("Gitea API base must be an HTTP(S) instance URL ending in /api/v1")
    token = os.environ.get("VIBE_GITEA_TOKEN", "")
    if not token:
        raise GuardError("Gitea job token is missing")
    url = f"{base}/repos/{repository}"
    escaped = urllib.parse.quote(tag, safe="")
    opener = urllib.request.build_opener(_NoRedirect())

    headers = {"Authorization": f"token {token}", "Accept": "application/json"}

    def api(path, *, payload=None, upload=None, size=None, missing_ok=False):
        method = "GET" if payload is None and upload is None else "POST"
        request_headers = dict(headers)
        data = None
        if payload is not None:
            data = json.dumps(payload).encode()
            request_headers["Content-Type"] = "application/json"
        if upload is not None:
            data = upload
            request_headers.update({"Content-Type": "application/octet-stream", "Content-Length": str(size)})
        try:
            req = urllib.request.Request(url + path, data=data, method=method, headers=request_headers)
            with opener.open(req, timeout=120 if upload is not None else 30) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            with exc:
                if missing_ok and exc.code == 404:
                    return None
                raise GuardError(f"Gitea {method} {path} returned HTTP {exc.code}") from exc
        except (OSError, ValueError) as exc:
            raise GuardError(f"Gitea {method} {path} failed or returned invalid JSON") from exc

    def document(result):
        if not isinstance(result, dict):
            raise GuardError("Gitea returned an unexpected response")
        return result

    dist = root / "dist"
    if dist.is_symlink() or (dist.exists() and not dist.is_dir()):
        raise GuardError("Gitea dist must be a real directory")
    artifacts = sorted(dist.iterdir()) if dist.is_dir() else []
    for artifact in artifacts:
        if artifact.is_symlink() or not artifact.is_file() or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._+-]*", artifact.name
        ):
            raise GuardError(f"Gitea dist entry is not a supported flat artifact: {artifact.name}")

    remote_tag = api(f"/tags/{escaped}", missing_ok=True)
    if remote_tag is None:
        raise GuardError("Gitea release requires an existing remote tag")
    remote_tag = document(remote_tag)
    remote_commit = remote_tag.get("commit")
    if (
        remote_tag.get("name") != tag or remote_tag.get("id") != tag_id
        or not isinstance(remote_commit, dict) or remote_commit.get("sha") != sha
    ):
        raise GuardError("Gitea remote tag does not match the local tag and checked-out commit")
    body = release_section(root, value)
    prerelease = bool(SEMVER.fullmatch(value).group(4))

    def matches(release):
        return (
            release.get("id") and release.get("tag_name") == tag and release.get("body") == body
            and release.get("draft") is False and release.get("prerelease") is prerelease
        )

    existing = api(f"/releases/tags/{escaped}", missing_ok=True)
    if existing is not None:
        release = document(existing)
        if not matches(release):
            raise GuardError("Gitea release already exists with different notes or status; left unchanged")
        print(f"Gitea release {tag} already exists and matches")
    else:
        release = document(api("/releases", payload={
            "tag_name": tag, "name": tag, "body": body, "target_commitish": sha,
            "draft": False, "prerelease": prerelease,
        }))
        if not matches(release):
            raise GuardError("Gitea did not confirm the expected release; inspect the remote before retrying")
        print(f"Created Gitea release {tag}")

    if artifacts:
        assets_path = f"/releases/{int(release['id'])}/assets"
        current = api(assets_path)
        if not isinstance(current, list) or any(not isinstance(asset, dict) for asset in current):
            raise GuardError("Gitea returned an unexpected attachment list")
        pending = []
        for artifact in artifacts:
            found = [asset for asset in current if asset.get("name") == artifact.name]
            if not found:
                pending.append(artifact)
            elif len(found) != 1 or not _gitea_asset_matches(
                opener, headers, parsed, found[0], artifact
            ):
                raise GuardError(f"Gitea attachment conflict: {artifact.name}; left unchanged")
            else:
                print(f"Gitea attachment {artifact.name} already matches")
        for artifact in pending:
            size = artifact.stat().st_size
            path = assets_path + "?" + urllib.parse.urlencode({"name": artifact.name})
            with artifact.open("rb") as stream:
                uploaded = document(api(path, upload=stream, size=size))
            if uploaded.get("name") != artifact.name or not _gitea_asset_matches(
                opener, headers, parsed, uploaded, artifact
            ):
                raise GuardError(f"Gitea did not confirm attachment contents: {artifact.name}")
            print(f"Uploaded Gitea attachment {artifact.name}")


def _sha256(stream, expected_size):
    digest = hashlib.sha256()
    remaining = expected_size
    while remaining:
        block = stream.read(min(remaining, 1024 * 1024))
        if not block:
            return None
        remaining -= len(block)
        digest.update(block)
    return None if stream.read(1) else digest.digest()


def _gitea_asset_matches(opener, headers, origin, asset, artifact):
    size = artifact.stat().st_size
    if asset.get("size") != size:
        return False
    url = asset.get("browser_download_url")
    try:
        download = urllib.parse.urlsplit(url) if isinstance(url, str) else None
        if not download or (download.scheme, download.netloc) != (origin.scheme, origin.netloc):
            raise GuardError("Gitea attachment download must stay on the configured instance")
        request = urllib.request.Request(url, headers=headers)
        with opener.open(request, timeout=120) as response, artifact.open("rb") as local:
            expected = _sha256(local, size)
            return expected is not None and _sha256(response, size) == expected
    except (OSError, ValueError) as exc:
        raise GuardError(f"Gitea could not verify attachment {artifact.name}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="command", required=True)
    check_p = sub.add_parser("check")
    check_p.add_argument("--base-ref")
    check_p.add_argument("--tag")
    notes_p = sub.add_parser("notes")
    notes_p.add_argument("--tag", required=True)
    notes_p.add_argument("--output", type=Path, required=True)
    gitee_p = sub.add_parser("publish-gitee")
    gitee_p.add_argument("--tag", required=True)
    gitee_p.add_argument("--owner", required=True)
    gitee_p.add_argument("--repo", required=True)
    gitee_p.add_argument("--api-base", default="https://gitee.com/api/v5")
    gitlab_p = sub.add_parser("publish-gitlab")
    gitlab_p.add_argument("--tag", required=True)
    gitlab_p.add_argument("--project-id", required=True)
    gitlab_p.add_argument("--api-base", required=True)
    gitlab_p.add_argument("--project-url", default="")
    gitea_p = sub.add_parser("publish-gitea")
    gitea_p.add_argument("--tag", required=True)
    gitea_p.add_argument("--repository", required=True)
    gitea_p.add_argument("--api-base", required=True)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "check":
            value = check(root, args.base_ref, args.tag)
            print(f"Version and changelog OK: {value}")
        elif args.command == "notes":
            value = check(root, None, args.tag)
            args.output.write_text(release_section(root, value), encoding="utf-8")
            print(f"Wrote {args.output}")
        elif args.command == "publish-gitee":
            publish_gitee(root, args.tag, args.owner, args.repo, args.api_base)
        elif args.command == "publish-gitea":
            publish_gitea(root, args.tag, args.repository, args.api_base)
        else:
            publish_gitlab(root, args.tag, args.project_id, args.api_base, args.project_url)
    except GuardError as exc:
        print(f"version-guard: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
