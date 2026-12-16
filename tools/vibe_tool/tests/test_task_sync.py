"""Black-box contract tests: exercise real HTTP transport only against literal loopback."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import shutil
import subprocess
import sys
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest

from test_codegraph_manifest import MANIFEST, snapshot

TOKEN = "temporary-token-do-not-print"
SCRIPT = "scripts/task_sync.py"


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    home = tmp_path / "team project"
    shutil.copytree(MANIFEST / "scripts", home / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    return home


def sync(app, *args, code=0):
    before = snapshot(app)
    result = subprocess.run([sys.executable, str(app / SCRIPT), *map(str, args)], cwd=app.parent,
                            env={**{k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"},
                                 "TEST_TOKEN": TOKEN}, timeout=25, text=True, capture_output=True)
    assert TOKEN not in result.stderr + result.stdout
    assert result.returncode == code and "Traceback" not in result.stderr, (args, result.stdout, result.stderr)
    assert before == snapshot(app)
    return json.loads(result.stdout) if code in (0, 1) else result.stderr


@contextmanager
def server(reply):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def respond(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            args = (self.command, self.path, json.loads(raw) if raw else None, self.headers)
            calls.append(args)
            status, data, headers = reply(*args)
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

        do_GET = do_POST = do_PUT = do_PATCH = respond

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as httpd:
        thread = Thread(target=httpd.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_port}/private/api", calls
        finally:
            httpd.shutdown()
            thread.join()


def issue(**fields):
    return dict({"id": 87, "number": 42, "title": "通知", "body": "details", "assignees": [],
                 "state": "open", "updated_at": "2026-01-01T12:00:00Z"}, **fields)


def flags(base, provider="github", repo="team/app"):
    return "--provider", provider, "--repo", repo, "--api-base", base, "--online", "--token-env", "TEST_TOKEN"


@pytest.mark.parametrize("provider,prefix,number,auth", [
    ("github", "/repos/team/app", "42", "Bearer "),
    ("gitea", "/repos/team/app", "42", "token "),
    ("gitee", "/repos/team/app", "IxY7", "token "),
    ("gitlab", "/projects/team%2Fsub%2Fapp", "42", ""),
])
def test_issues_and_pull_protocol(app, provider, prefix, number, auth):
    gl = provider == "gitlab"
    repo = "team/sub/app" if gl else "team/app"
    field = "description" if gl else "body"
    who = {"username" if gl else "login": "lin"}
    prefix = "/private/api" + prefix
    items = prefix + "/issues"
    new = "/private/api/repos/team/issues" if provider == "gitee" else items
    detail = items + "/" + number
    update = new + "/" + number
    comments = detail + ("/notes" if gl else "/comments")
    pull = prefix + ("/merge_requests/4" if gl else "/pulls/4")
    row = None
    notes = []

    def reply(method, url, data, headers):
        nonlocal row
        address = urlsplit(url)
        path = address.path
        if path == pull:
            pr = dict(iid=4, source_branch="topic", target_branch="main", sha="a"*40) if gl else dict(
                number=4, head={"ref": "topic", "sha": "a"*40}, base={"ref": "main", "sha": "b"*40})
            return 200, dict(pr, id=2, state="opened" if gl else "open", merged=False), {}
        if method == "GET" and path in (items, comments):
            found = notes if path == comments else [row] if row else []
            return 200, found, {"X-Total-Count": str(len(found))}
        if method == "POST" and path == new:
            row = issue(**data, number=number, iid=42, assignees=[who], state="opened" if gl else "open")
            return 201, row, {}
        if method == "GET" and path == detail:
            return 200, row, {}
        if method == "POST" and path == comments:
            notes.append(dict(data, id=len(notes)+1, user=who))
            return 201, notes[-1], {}
        if method == ("PUT" if gl else "PATCH") and path == update:
            row["state"] = ("closed" if data["state_event"] == "close" else "opened") if gl else data["state"]
            return 200, row, {}
        return 404, {}, {}

    (app / "VIBE_COLLABORATION").write_text("team")
    with server(reply) as (base, calls):
        args = flags(base, provider, repo)

        def write(*action):
            count = sum(c[0] != "GET" for c in calls)
            preview = sync(app, *action, *args)
            assert preview["mode"] == "team" and not preview["written"] and preview["status"] == "preview"
            assert sum(c[0] != "GET" for c in calls) == count
            invocation = (*action, *args, "--apply", "--expect", preview["expect"])
            assert sync(app, *invocation)["written"]
            assert sync(app, *invocation)["status"] == "already-present"
            assert sum(c[0] != "GET" for c in calls) == count + 1

        write("create", "--key", "N-create", "--title", "通知", "--body", "需求")
        current = sync(app, "read", number, "--comments", *args)
        assert current["issue"]["assignees"] == ["lin"] and current["issue"]["number"] == number
        assert current["changes"] is None and current["issue"]["state"] == "open"
        old = app.parent / "initial.json"
        old.write_text(json.dumps(current))
        write("comment", number, "--body", "请复核", "--key", "N-handoff")
        write("state", number, "closed")
        changed = sync(app, "read", number, "--comments", "--since", old, *args)
        assert set(changed["changes"]) == {"state", "comments"}
        assert not changed["acceptance_verified"] and changed["comments"][0]["author"] == "lin"
        assert changed["issue"]["revision"] != current["issue"]["revision"]
        assert sync(app, "pull", "4", *args)["pull"]["head"] == "a"*40
        write("state", number, "open")
        assert sync(app, "read", number, *args)["issue"]["state"] == "open"
    for method, url, data, headers in calls:
        assert headers["PRIVATE-TOKEN" if gl else "Authorization"] == auth + TOKEN
        assert TOKEN not in url and TOKEN not in str(data)
        if urlsplit(url).path == items and method == "GET":
            query = parse_qs(urlsplit(url).query)
            assert query["state"] == ["all"] and query["limit" if provider == "gitea" else "per_page"] == ["50"]
    created, comment, close, reopen = [c[2] for c in calls if c[0] != "GET"]
    extra = {"repo": "app"} if provider == "gitee" else {}
    assert created == {**extra, "title": "通知", field: "需求\n\n<!-- vibe:N-create -->"}
    assert comment == {"body": "请复核\n\n<!-- vibe:N-handoff -->"}
    assert close == ({"state_event": "close"} if gl else {**extra, "state": "closed"})
    assert reopen == ({"state_event": "reopen"} if gl else {**extra, "state": "open"})


def test_mutation_bound_to_request_revision_and_exact_instance(app):
    row = issue()
    with server(lambda *a: (200, row, {})) as (base, calls):
        args = ("state", "42", "closed", *flags(base))
        token = sync(app, *args)["expect"]
        assert "--expect" in sync(app, *args, "--apply", code=2)
        assert "changed" in sync(app, "state", "42", "closed", *flags(base, repo="other/app"),
                                 "--apply", "--expect", token, code=2)
        row["assignees"] = [{"login": "another"}]  # same timestamp
        assert "changed" in sync(app, *args, "--apply", "--expect", token, code=2)
        assert all(c[0] == "GET" for c in calls)


def test_two_pages_duplicate_and_pr_exclusion(app):
    def reply(method, url, *_):
        n = int(parse_qs(urlsplit(url).query)["page"][0])
        if n == 1:
            return 200, [issue(pull_request={}, number=9)], {"Link": '<https://unused.invalid/>; rel="next"'}
        return 200, [issue(id=99, body="描述\n\n<!-- vibe:key -->")], {"X-Total-Count": "2"}

    with server(reply) as (base, calls):
        args = ("create", "--key", "key", "--body", "描述", "--title", "通知", *flags(base))
        assert sync(app, *args)["status"] == "already-present"
        assert len(calls) == 2
        assert "key already used" in sync(app, *args, "--body", "不同描述", code=2)
        assert "title exists" in sync(app, *args, "--key", "other", code=2)
        assert all(c[0] == "GET" for c in calls)


def test_uncertain_write_stops_and_recovery_is_read_only(app):
    notes = []

    def reply(method, url, data, headers):
        if method == "POST":
            notes.append({"id": 11, **data})
            return 502, {"error": TOKEN}, {}
        if "/comments" in url:
            return 200, notes, {"X-Total-Count": str(len(notes))}
        return 200, issue(), {}

    with server(reply) as (base, calls):
        args = ("comment", "42", "--key", "42-rev", "--body", "评审结果", *flags(base))
        fp = sync(app, *args)["expect"]
        assert "uncertain" in sync(app, *args, "--apply", "--expect", fp, code=3)
        assert sync(app, *args)["receipt"]["id"] == 11
        assert sum(c[0] == "POST" for c in calls) == 1


def test_write_requires_readback(app):
    def reply(method, *args):
        return 200, issue(state="closed" if method == "PATCH" else "open"), {}

    with server(reply) as (base, calls):
        args = ("state", "42", "closed", *flags(base))
        fp = sync(app, *args)["expect"]
        assert "uncertain" in sync(app, *args, "--apply", "--expect", fp, code=3)
        assert [c[0] for c in calls] == ["GET", "GET", "PATCH", "GET"]


@pytest.mark.parametrize("status,body", [
    (301, {}), (307, {}), (401, TOKEN), (429, TOKEN), (200, b'{"id":1,"id":2}'),
    (200, b'{"id":NaN}'), (200, None), (200, issue(number=41)), (200, issue(pull_request={})),
    (200, issue(assignees=[{"unknown": "user"}])), (200, issue(state="")),
])
def test_fail_closed_on_bad_response(app, status, body):
    with server(lambda *a: (status, body, {"Location": "/private/api/redirect"})) as (base, calls):
        sync(app, "read", 42, *flags(base), code=2)
        assert len(calls) == 1


@pytest.mark.parametrize("base", [
    "https://user:password@team.local/api", "http://code.internal/api", "https://a/api?q=secret",
    "http://127.0.0.1:100/../bad", "http://127.0.0.1@internal", "file:///a", "https://host:70000/api",
    "https://team.local/a#b", "https://a/b\\c",
])
def test_reject_unsafe_endpoint_before_network(app, base):
    sync(app, "read", 42, *flags(base), code=2)


def test_offline_mode_and_ambiguous_hosts(app):
    with server(lambda *a: (404, {}, {})) as (base, calls):
        for mode in (None, "solo", "team", "cross-team"):
            if mode:
                (app / "VIBE_COLLABORATION").write_text(mode)
            data = sync(app, "read", "42", "--repo", "acme/app", "--api-base", base, "--token-env", "UNSET")
            assert data["source"]["provider"] == "github"
            assert not data["network_performed"] and data["mode"] == (mode or "solo")
        (app / "VIBE_COLLABORATION").write_text("wrong")
        sync(app, "read", 42, *flags(base), code=2)
        (app / "VIBE_COLLABORATION").write_text("solo")
        sync(app, "read", 42, "--repo", "a/b", "--online", code=2)
        sync(app, "read", 42, *flags(base), "--token-env", "NOT_SET_TEST", code=2)
        sync(app, "comment", 42, "--body", "/close", "--key", "A", *flags(base), code=2)
        sync(app, "read", "1/2", *flags(base), code=2)
        sync(app, "state", 42, "closed", "--repo", "team/app", "--apply", code=2)
        assert not calls


def test_saved_provider_unknown_host_explicit_base_and_multiple_remotes(app):
    def git(*args):
        subprocess.run(["git", *args], cwd=app, check=True, capture_output=True)

    git("init", "-q")
    git("remote", "add", "one", "ssh://git@code.internal:2222/team/app.git")
    (app / ".vibe-tool").mkdir()
    path = app / ".vibe-tool/installations.json"
    path.write_text(json.dumps({"schema_version": 1, "manifests": {"vibe-coding": {"options": {"provider": "gitea"}}}}))
    assert "--api-base" in sync(app, "read", 42, code=2)
    addr = "https://code.internal:3443/prefix/api/v1"
    target = sync(app, "read", "42", "--api-base", addr)["source"]
    assert target == {"repo": "team/app", "api_base": addr, "provider": "gitea"}
    git("remote", "add", "two", "https://github.com/org/app.git")
    sync(app, "read", "42", "--api-base", addr, code=2)
    assert sync(app, "read", 42, "--remote", "one", "--api-base", addr)["source"] == target
    sync(app, "read", "42", "--remote", "one", "--api-base", "https://other.internal/", code=2)
    sync(app, "read", "42", "--remote", "two", code=2)
    path.write_text(path.read_text().replace("gitea", "git"))
    sync(app, "read", "42", "--remote", "one", "--api-base", addr, code=2)
    assert sync(app, "read", 42, "--remote", "two", "--provider", "github")["source"]["provider"] == "github"


def test_summary_leaf_unknown_offline_snapshot_and_parent_hierarchy(app):
    path = app.parent / "plan.json"
    tasks = [{"id": "all", "milestone": "M"}, {"id": "P", "parent": "all", "issue": "1"},
             {"id": "A", "parent": "P", "issue": "42"}, {"id": "B", "parent": "P", "issue": "44"}]
    path.write_text(json.dumps({"schema_version": 1, "tasks": tasks}))

    def reply(method, url, *args):
        return (200, issue(state="closed"), {}) if url.endswith("42") else (403, {}, {})

    with server(reply) as (base, calls):
        offline = sync(app, "summary", path, code=1)
        assert not calls and offline["unknown"] == ["A", "B"]
        live = sync(app, "summary", path, *flags(base), code=1)
        assert live["counted"] == 2 and live["excluded_parents"] == ["P", "all"]
        assert len(calls) == 2 and live["unknown"] == ["B"]
        assert live["milestones"]["M"]["A"]["acceptance"] == "unknown"
        assert live["milestones"]["M"]["A"]["state"] == "closed"
        saved = sync(app, "read", 42, *flags(base))
        (path.parent / "old.json").write_text(json.dumps(saved))
        tasks[2] = {"id": "A", "parent": "P", "record": "old.json"}
        tasks[3] = {"id": "B", "parent": "P", "unknown": "outside scope"}
        path.write_text(json.dumps({"schema_version": 1, "tasks": tasks}))
        cached = sync(app, "summary", path, code=1)
        assert cached["milestones"]["M"]["A"]["cached"] and not cached["network_performed"]
        assert len(calls) == 3


@pytest.mark.parametrize("rows", [
    [{"id": "a", "parent": "b", "issue": "1"}, {"id": "b", "parent": "a"}],
    [{"id": "a", "issue": "1"}, {"id": "a", "issue": "2"}],
    [{"id": "a", "issue": "1"}, {"id": "b", "issue": "1"}],
    [{"id": "a", "issue": "1", "record": "a.json"}],
    [{"id": "a", "parent": "missing"}],
])
def test_malformed_summary(app, rows):
    plan = app.parent / "tasks.json"
    plan.write_text(json.dumps({"schema_version": 1, "tasks": rows}))
    sync(app, "summary", plan, code=2)


def test_summary_replays_real_local_checkpoint_and_handoff(app):
    from test_task_context import save
    from test_codegraph_manifest import ok, run
    (app / "VIBE_COLLABORATION").write_text("team")
    tmp = app.parent
    ok(save(app, tmp / "A.json", "--state", "done", "--evidence", "E:1", task="A"))
    ok(save(app, tmp / "B.json", "--state", "working", "--blocked", "mail", task="B"))
    handoff = [sys.executable, app / "scripts/task_handoff.py", tmp / "B-owner.json"]
    ok(run([*handoff, "register", "--actor", "lead", "--scope", "page",
            "--checkpoint", tmp / "B.json", "--artifact", "page:v3"], cwd=app))
    ok(run([*handoff, "claim", "--actor", "Lin", "--rev", "1"], cwd=app))
    ok(run([*handoff, "offer", "--actor", "Lin", "--rev", "2", "--id", "H-7",
            "--to", "Zhou", "--unshared", "none"], cwd=app))
    plan = tmp / "summary.json"
    plan.write_text(json.dumps({"schema_version": 1, "tasks": [
        {"id": "A", "record": "A.json"}, {"id": "B", "record": "B-owner.json"}]}))
    before = snapshot(tmp)
    group = sync(app, "summary", plan)["milestones"]["unassigned"]
    assert group["A"]["acceptance"] == "recorded" and group["A"]["evidence"] == ["E:1"]
    assert group["B"]["owner"] == "Lin" and group["B"]["handoff"] and group["B"]["blocked"] == ["mail"]
    assert before == snapshot(tmp)
    (app / "VIBE_COLLABORATION").write_text("solo")
    data = sync(app, "summary", plan, code=1)
    assert data["mode"] == "solo" and data["unknown"] == ["A", "B"]


def test_changed_thread_invalidates_comment_preview_and_rejects_stale_source(app):
    notes = []

    def reply(method, url, *args):
        if "/comments" in url:
            return 200, notes, {"X-Total": str(len(notes))}
        return 200, issue(), {}

    with server(reply) as (base, calls):
        previous = sync(app, "read", 42, *flags(base))
        path = app.parent / "old.json"
        path.write_text(json.dumps(previous))
        sync(app, "read", 42, "--since", path, *flags(base, repo="other/team"), code=2)
        cmd = ("comment", "42", "--key", "comment-1", "--body", "update", *flags(base))
        fingerprint = sync(app, *cmd)["expect"]
        notes.append({"id": 2, "body": "new information"})
        assert "changed" in sync(app, *cmd, "--apply", "--expect", fingerprint, code=2)
        assert {row[0] for row in calls} == {"GET"}


def test_incomplete_list_never_authorizes_writes(app):
    with server(lambda *a: (200, [issue()], {"X-Total-Count": "5"})) as (base, calls):
        assert "Repeated page" in sync(app, "create", "--key", "N-8", "--title", "New",
                                       "--body", "Test", *flags(base), code=2)
        assert [c[0] for c in calls] == ["GET", "GET"]
