"""Gitea Release HTTP contract with real local Git references and no external writes."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import pytest


GUARD = Path(__file__).resolve().parents[3] / "manifests/vibe-coding/scripts/version_guard.py"
REPO_PATH = "/gitea/api/v1/repos/team/example"


@pytest.fixture(params=["1.2.3+build.4", "1.2.3-rc.1"])
def release_repo(tmp_path, request):
    value = request.param
    notes = f"## [{value}] - 2026-12-07\n\n### Fixed\n- Keep export ordering stable.\n"
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n" + notes, encoding="utf-8")
    (tmp_path / "VERSION").write_text(value + "\n", encoding="utf-8")

    def git(*args):
        return subprocess.check_output(["git", "-C", str(tmp_path), *args], text=True).strip()

    git("init", "--quiet", "--template=")
    git("add", ".")
    git("-c", "user.email=test@example.invalid", "-c", "user.name=Tester", "commit", "-qm", "release")
    git("-c", "user.email=test@example.invalid", "-c", "user.name=Tester",
        "tag", "-a", f"v{value}", "-m", "release")
    return tmp_path, f"v{value}", git("rev-parse", "HEAD"), git("rev-parse", f"refs/tags/v{value}"), notes


@pytest.fixture
def api():
    state = {"requests": [], "posts": [], "tag": None, "release": None, "redirect": False, "assets": {}, "upload_count": 0, "fail_name": None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, payload, headers=()):
            raw = json.dumps(payload).encode()
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            state["requests"].append((self.command, self.path, self.headers.get("Authorization")))
            if state["redirect"] and self.path != "/must-not-follow":
                self.reply(302, None, [("Location", "/must-not-follow")])
                return
            tagged = state["tag"]
            if tagged and self.path == f"{REPO_PATH}/tags/{quote(tagged['name'], safe='')}":
                self.reply(200, tagged)
            elif state["release"] and self.path == (
                f"{REPO_PATH}/releases/tags/{quote(state['release']['tag_name'], safe='')}"
            ):
                self.reply(200, state["release"])
            elif self.path == f"{REPO_PATH}/releases/1/assets":
                self.reply(200, [asset for asset, _ in state["assets"].values()])
            elif self.path.startswith("/attachments/") and self.path.partition("/attachments/")[2] in state["assets"]:
                _, raw = state["assets"][self.path.partition("/attachments/")[2]]
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            else:
                # A rejected response must never expose its contents in job logs.
                self.reply(404, {"error": "fixture-token"})

        def do_POST(self):
            state["requests"].append((self.command, self.path, self.headers.get("Authorization")))
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            path = urlsplit(self.path)
            if path.path == f"{REPO_PATH}/releases/1/assets":
                assert self.headers["Content-Type"] == "application/octet-stream"
                name = parse_qs(path.query)["name"][0]
                if name == state["fail_name"]:
                    self.reply(503, {"error": "fixture upload interruption"})
                    return
                state["upload_count"] += 1
                asset = {"id": state["upload_count"], "name": name, "size": len(raw),
                         "browser_download_url": f"http://127.0.0.1:{self.server.server_port}/attachments/{name}"}
                state["assets"][name] = asset, raw
                self.reply(201, asset)
                return
            payload = json.loads(raw)
            state["posts"].append(payload)
            state["release"] = {**payload, "id": 1}
            self.reply(201, state["release"])

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/gitea/api/v1", state
        finally:
            server.shutdown()
            thread.join(timeout=5)


def publish(root, tag, base):
    return subprocess.run(
        [sys.executable, str(GUARD), "publish-gitea", "--tag", tag,
         "--repository", "team/example", "--api-base", base],
        cwd=root, text=True, capture_output=True, check=False, timeout=10,
        env={**os.environ, "VIBE_GITEA_TOKEN": "fixture-token", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"},
    )


def test_gitea_releases_existing_tag_once_and_retains_manual_changes(release_repo, api):
    root, tag, sha, tag_id, notes = release_repo
    base, state = api
    state["tag"] = {"name": tag, "id": tag_id, "commit": {"sha": sha}}
    result = publish(root, tag, base)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"Created Gitea release {tag}"
    assert state["requests"] == [
        ("GET", f"{REPO_PATH}/tags/{quote(tag, safe='')}", "token fixture-token"),
        ("GET", f"{REPO_PATH}/releases/tags/{quote(tag, safe='')}", "token fixture-token"),
        ("POST", f"{REPO_PATH}/releases", "token fixture-token"),
    ]
    assert state["posts"] == [{
        "tag_name": tag, "name": tag, "body": notes,
        "target_commitish": sha, "draft": False, "prerelease": "-rc." in tag,
    }]
    again = publish(root, tag, base)
    assert again.returncode == 0, again.stderr
    assert "already exists and matches" in again.stdout
    state["release"]["body"] = "Manually edited notes"
    conflict = publish(root, tag, base)
    assert conflict.returncode != 0
    assert "left unchanged" in conflict.stderr
    assert state["release"]["body"] == "Manually edited notes"
    assert len(state["posts"]) == 1


def test_gitea_does_not_publish_on_missing_moved_or_redirected_tag(release_repo, api):
    root, tag, sha, tag_id, _ = release_repo
    base, state = api
    mismatch = publish(root, "v9.9.9", base)
    assert mismatch.returncode != 0
    assert "differs from" in mismatch.stderr
    assert not state["requests"]

    missing = publish(root, tag, base)
    assert missing.returncode != 0
    assert "existing remote tag" in missing.stderr
    assert "fixture-token" not in missing.stderr
    state["tag"] = {"name": tag, "id": tag_id, "commit": {"sha": "a" * 40}}
    moved = publish(root, tag, base)
    assert moved.returncode != 0
    assert "does not match the local tag and checked-out commit" in moved.stderr
    state["tag"] = {"name": tag, "id": "b" * 40, "commit": {"sha": sha}}
    replaced = publish(root, tag, base)
    assert replaced.returncode != 0
    assert "does not match the local tag and checked-out commit" in replaced.stderr

    state["requests"].clear()
    state["redirect"] = True
    redirected = publish(root, tag, base)
    assert redirected.returncode != 0
    assert "HTTP 302" in redirected.stderr
    assert len(state["requests"]) == 1
    assert not state["posts"]


def test_gitea_recovers_partial_upload_then_rejects_same_size_conflict(release_repo, api):
    root, tag, sha, tag_id, _ = release_repo
    base, state = api
    state["tag"] = {"name": tag, "id": tag_id, "commit": {"sha": sha}}
    dist = root / "dist"
    dist.mkdir()
    (dist / "app+linux.bin").write_bytes(b"ABCD")
    (dist / "guide.tar.gz").write_bytes(b"guide")
    state["fail_name"] = "guide.tar.gz"
    partial = publish(root, tag, base)
    assert partial.returncode != 0
    assert "HTTP 503" in partial.stderr
    assert list(state["assets"]) == ["app+linux.bin"]

    state["fail_name"] = None
    again = publish(root, tag, base)
    assert again.returncode == 0, again.stderr
    assert "attachment app+linux.bin already matches" in again.stdout
    assert state["assets"]["guide.tar.gz"][1] == b"guide"
    assert state["upload_count"] == 2
    (dist / "app+linux.bin").write_bytes(b"WXYZ")
    (dist / "extra.zip").write_bytes(b"other")
    conflict = publish(root, tag, base)
    assert conflict.returncode != 0
    assert "attachment conflict" in conflict.stderr
    assert state["assets"]["app+linux.bin"][1] == b"ABCD"
    assert "extra.zip" not in state["assets"]
    assert len(state["posts"]) == 1
