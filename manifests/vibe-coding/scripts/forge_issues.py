"""Small, explicit REST adapters. Git remotes identify projects, not credential destinations."""
from __future__ import annotations

import http.client
import json
import os
import re
from urllib.parse import quote, urlencode, urlsplit

from architecture_delivery import invalid_constant, nonblank, unique_object
from collaboration_data import commit, digest
from git_collaboration import git, recorded_provider, remote_info

PUBLIC = {
    "github": ("github.com", "https://api.github.com"),
    "gitlab": ("gitlab.com", "https://gitlab.com/api/v4"),
    "gitee": ("gitee.com", "https://gitee.com/api/v5"),
    "gitea": ("gitea.com", "https://gitea.com/api/v1"),
}
SIZE_LIMIT = 4 * 1024 * 1024
PAGE_LIMIT = 50


def check_api_base(raw):
    # Never build a token destination from the contents of a checkout.
    if not raw.isascii() or re.search(r"[\s\\@?#%]|[\x00-\x1f\x7f]", raw):
        raise ValueError("Expected a clean HTTPS API base without credentials, query or fragment")
    parsed = urlsplit(raw)
    if (not parsed.hostname or not re.fullmatch(r"[a-z0-9.:_-]+", parsed.hostname)
            or parsed.netloc.endswith(":") or parsed.port == 0
            or any(p in (".", "..") for p in parsed.path.split("/"))):
        raise ValueError("Invalid API host, port or path")
    if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "::1")):
        raise ValueError("HTTPS required (only literal loopback may use HTTP)")
    return parsed


def destination(root, args):
    info = None
    if not args.repo:
        if not (root / ".git").exists():
            raise ValueError("No Git project; set --repo owner/repo and --api-base")
        names = git(root, "remote").splitlines()
        name = args.remote or (names[0] if len(names) == 1 else None)
        if name not in names or name.startswith("-"):
            raise ValueError("Select a configured --remote or specify --repo")
        info = remote_info(name, git(root, "remote", "get-url", "--", name))
        if not info["host"]:
            raise ValueError("Local Git has no Issue endpoint; use local checkpoints")
    provider = args.provider or recorded_provider(root)
    known = info and info["provider"] != "unknown"
    if provider == "git":
        raise ValueError("Local Git project: select an explicit --provider for this request")
    if provider == "auto":
        if info and not known:
            raise ValueError("Unknown Git host: specify --provider and --api-base")
        provider = info["provider"] if known else "github"
    if known and provider != info["provider"]:
        raise ValueError("Provider and public remote disagree; check the selected project")
    repo = args.repo or info["repository"]
    parts = (repo or "").split("/")
    if (len(parts) < 2 or (provider != "gitlab" and len(parts) != 2)
            or any(not re.fullmatch(r"[\w.-]+", p) or p in (".", "..") for p in parts)):
        raise ValueError("Expected owner/repo (GitLab also supports nested groups); use --repo")
    host, base = PUBLIC[provider]
    if args.api_base:
        base = args.api_base.rstrip("/")
        parsed = check_api_base(base)
        expected_hosts = {info["host"]} if info else set()
        if known:
            expected_hosts.add(urlsplit(PUBLIC[provider][1]).hostname)
        if info and parsed.hostname not in expected_hosts:
            raise ValueError("API and remote hosts differ; explicitly select --repo and --api-base")
    elif ((info and (info["host"] != host or info["port"] is not None))
          or (not info and args.online)):
        raise ValueError("Set --api-base explicitly for a private, nonstandard or standalone target")
    return {"provider": provider, "api_base": base, "repo": repo}


class Forge:
    def __init__(self, target, token_env):
        self.target = target
        self.provider = target["provider"]
        self.base = check_api_base(target["api_base"])
        self.headers = {"Accept": "application/json", "User-Agent": "vibe-coding-task-sync"}
        if token_env:
            secret = os.environ.get(token_env, "")
            if not re.fullmatch(r"[!-~]+", secret):
                raise ValueError("Token environment variable is empty or invalid")
            if self.provider == "gitlab":
                self.headers["PRIVATE-TOKEN"] = secret
            else:
                scheme = "Bearer" if self.provider == "github" else "token"
                self.headers["Authorization"] = f"{scheme} {secret}"
        repo = target["repo"]
        self.prefix = ("/projects/" + quote(repo, safe="") if self.provider == "gitlab"
                       else "/repos/" + quote(repo))
        self.issues = self.prefix + "/issues"
        self.create_path = (self.prefix.rsplit("/", 1)[0] + "/issues"
                            if self.provider == "gitee" else self.issues)

    def request(self, path, method="GET", data=None):
        """No retries, redirects, error bodies, ambient auth or pagination links from servers."""
        transport = http.client.HTTPSConnection if self.base.scheme == "https" else http.client.HTTPConnection
        conn = transport(self.base.hostname, self.base.port, timeout=15)
        headers = dict(self.headers)
        body = None
        if data is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(data, ensure_ascii=False).encode()
        try:
            conn.request(method, self.base.path + path, body, headers)
            response = conn.getresponse()
            if not 200 <= response.status < 300:
                raise ValueError(f"{method} HTTP {response.status}; check target, access and current state")
            raw = response.read(SIZE_LIMIT + 1)
            if len(raw) > SIZE_LIMIT:
                raise ValueError("Forge response exceeds the size limit")
            try:
                result = json.loads(raw.decode(), object_pairs_hook=unique_object, parse_constant=invalid_constant)
            except (ValueError, RecursionError):
                raise ValueError("Expected valid JSON from the forge") from None
            return result, response.headers
        except (http.client.HTTPException, OSError) as exc:
            raise ValueError(f"Forge {method} failed ({type(exc).__name__}); check host and TLS") from None
        finally:
            conn.close()

    def pages(self, path, **params):
        """Read a bounded set, failing closed when duplicate detection would be incomplete."""
        seen = set()
        size = "limit" if self.provider == "gitea" else "per_page"
        for page in range(1, PAGE_LIMIT + 1):
            query = urlencode({**params, "page": page, size: 50})
            rows, headers = self.request(path + "?" + query)
            if not isinstance(rows, list):
                raise ValueError("Expected a result list")
            for row in rows:
                key = object_id(row)
                if key in seen:
                    raise ValueError("Repeated page or changed list; refresh before writing")
                seen.add(key)
                yield row
            link = headers.get("Link", "")
            more = 'rel="next"' in link or bool(headers.get("X-Next-Page"))
            total = headers.get("X-Total-Count") or headers.get("X-Total")
            if total and total.isdecimal() and len(seen) < int(total):
                more = True
            if not rows and more:
                raise ValueError("Incomplete pagination; check the forge")
            if not more and (not rows or link or "X-Next-Page" in headers
                             or (total and total.isdecimal() and len(seen) == int(total))):
                return
            # Without page metadata even a short page may be capped by the server.
        raise ValueError("Page limit reached; inspect the existing thread before writing")

    def number(self, value, pull=False):
        rule = r"[0-9A-Za-z]+" if self.provider == "gitee" and not pull else r"[1-9][0-9]*"
        if type(value) not in (int, str) or not re.fullmatch(rule, str(value)):
            raise ValueError("Invalid Issue or pull request number")
        return str(value)

    def item_path(self, number):
        return self.issues + "/" + self.number(number)

    def comments_path(self, number):
        return self.item_path(number) + ("/notes" if self.provider == "gitlab" else "/comments")

    def comments(self, number):
        for item in self.pages(self.comments_path(number)):
            yield {"id": object_id(item), "body": content(item, "body"),
                   "author": username(item.get("author") or item.get("user")),
                   "updated_at": item.get("updated_at")}

    def existing(self):
        params = {"state": "all"}
        if self.provider == "gitea":
            params["type"] = "issues"
        if self.provider == "gitlab":
            params["scope"] = "all"
        for row in self.pages(self.issues, **params):
            if row.get("pull_request") is None:
                yield self.issue(row)

    def issue(self, row, expected=None):
        oid = object_id(row)
        if row.get("pull_request") is not None:
            raise ValueError("Received a pull request, not an issue")
        gl = self.provider == "gitlab"
        number = self.number(row.get("iid" if gl else "number"))
        if expected is not None and number != expected:
            raise ValueError("Unexpected issue identity")
        users = row.get("assignees") or ([row["assignee"]] if row.get("assignee") else [])
        if not isinstance(users, list):
            raise ValueError("Invalid assignee list")
        if any(not user for user in users):
            raise ValueError("Invalid assignee identity")
        owners = sorted({username(user) for user in users})
        state = nonblank(row.get("state"), "state")
        data = dict(source=self.target, id=oid, number=number,
                    title=nonblank(row.get("title"), "title"),
                    body=content(row, "description" if gl else "body"),
                    state="open" if state == "opened" else state,
                    assignees=owners, updated_at=row.get("updated_at"),
                    labels=row.get("labels"), milestone=row.get("milestone"))
        return dict(data, revision=digest(data))

    def read(self, number):
        return self.issue(self.request(self.item_path(number))[0], expected=number)

    def mutation(self, action, number, title, text, state):
        """Return only the intended fields; never assign, claim or rewrite an issue description."""
        if action == "comment":
            return self.comments_path(number), "POST", {"body": text}
        gl = self.provider == "gitlab"
        if action == "create":
            data = {"title": title, "description" if gl else "body": text}
            path, method = self.create_path, "POST"
        elif gl:
            return self.item_path(number), "PUT", {"state_event": "close" if state == "closed" else "reopen"}
        else:
            path = self.create_path + "/" + self.number(number)
            method, data = "PATCH", {"state": state}
        if self.provider == "gitee":
            data["repo"] = self.target["repo"].split("/")[1]
        return path, method, data

    def pull(self, number):
        gl = self.provider == "gitlab"
        url = self.prefix + ("/merge_requests/" if gl else "/pulls/") + self.number(number, pull=True)
        row = self.request(url)[0]
        oid = object_id(row)
        if self.number(row.get("iid" if gl else "number"), pull=True) != number:
            raise ValueError("Unexpected PR/MR identity")
        if gl:
            branch, target, head = row.get("source_branch"), row.get("target_branch"), row.get("sha")
        else:
            if not all(isinstance(row.get(k), dict) for k in ("base", "head")):
                raise ValueError("Incomplete pull request branches")
            branch, target, head = row["head"].get("ref"), row["base"].get("ref"), row["head"].get("sha")
        state = nonblank(row.get("state"), "state")
        merged = state == "merged" or row.get("merged") is True or bool(row.get("merged_at"))
        # GitLab diff_refs.base_sha is the merge base, not the target tip.
        base = None if gl else row["base"].get("sha")
        return dict(source=self.target, number=number, id=oid, state=state,
                    branch=nonblank(branch, "branch"), target=nonblank(target, "target"),
                    head=commit(head), base=commit(base) if base else None, merged=merged,
                    merge_commit=row.get("merge_commit_sha") if merged else None,
                    updated_at=row.get("updated_at"), reviews_verified=False, ci_verified=False)


def content(item, key):
    value = item.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Invalid text field from forge")
    return value.replace("\r\n", "\n")


def username(user):
    if user is None:
        return None
    if not isinstance(user, dict):
        raise ValueError("Expected a user object")
    return nonblank(user.get("username") or user.get("login"), "user")


def object_id(row):
    if not isinstance(row, dict) or type(row.get("id")) is not int or row["id"] <= 0:
        raise ValueError("Expected a forge object with a positive integer id")
    return row["id"]
