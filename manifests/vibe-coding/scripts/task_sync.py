#!/usr/bin/env python3
"""Inspect one task source at a time. Network and writes require separate, explicit options."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from architecture_delivery import nonblank, obj, path_parts, seq
from collaboration_mode import project_root, read_mode
from collaboration_data import digest, load, mapping, version
from forge_issues import PUBLIC, Forge, content, destination, object_id
from parallel_check import cycles
from task_context import validate
from task_handoff import load as responsibility


def old_issue(report):
    mapping(report, "snapshot")
    version(report)
    issue = mapping(report.get("issue"), "snapshot.issue")
    if (report.get("action") != "read" or report.get("network_performed") is not True
            or issue.get("revision") != digest({k: v for k, v in issue.items() if k != "revision"})):
        raise ValueError("Expected an unchanged online read snapshot")
    obj(issue, {"source", "id", "number", "title", "body", "state", "assignees", "updated_at",
                "labels", "milestone", "revision"}, "snapshot.issue")
    return issue


def read(forge, args):
    issue = forge.read(args.number)
    result = {"issue": issue, "changes": None, "acceptance_verified": False}
    if args.comments:
        result["comments"] = list(forge.comments(args.number))
    if args.since:
        previous = load(args.since)
        old = old_issue(previous)
        if any(old[k] != issue[k] for k in ("source", "id", "number")):
            raise ValueError("--since must refer to the same instance, repository and issue")
        delta = [k for k in issue if issue[k] != old[k] and k != "revision"]
        if args.comments and "comments" in previous and previous["comments"] != result["comments"]:
            delta.append("comments")
        result.update(changes=delta, previous_revision=old["revision"],
                      comments_compared=args.comments and "comments" in previous)
    return result


def remote_status(issue):
    return dict(source=issue["source"], number=issue["number"], revision=issue["revision"],
                assignees=issue["assignees"], state=issue["state"], acceptance="unknown")


def from_record(root, row, mode):
    # A summary may name local JSON next to it, not commands, remote URLs or arbitrary host files.
    path_parts(row["record"], "record")
    path = root / row["record"]
    if path.suffix != ".json" or root not in path.resolve().parents or not path.is_file():
        raise ValueError("Expected a local JSON record under the summary directory")
    data = mapping(load(path), "record")
    if "issue" in data:
        return dict(remote_status(old_issue(data)), cached=True)
    if "events" in data:
        if mode == "solo":
            raise ValueError("Team responsibility records do not apply to Solo")
        _, current = responsibility(path, mode)
        checkpoint = current["checkpoint"]
        state = current["state"]
        extra = dict(owner=current["owner"], revision=current["revision"], handoff=current["pending"] is not None)
    else:
        checkpoint = validate(data)
        state = checkpoint["state"]
        extra = dict(owner=checkpoint["owner"], revision=checkpoint["revision"], handoff=None)
    if checkpoint["task"] != row["id"] or checkpoint["mode"] != mode:
        raise ValueError("Task or project mode differs; reconcile the record")
    return dict(extra, state=state, blocked=checkpoint["blocked"], source=checkpoint["source"] or row["record"],
                acceptance="recorded" if state == "done" else "unknown", evidence=checkpoint["evidence"])


def summary(args, root, mode):
    data = obj(load(args.plan), {"schema_version", "tasks"}, "summary")
    version(data)
    tasks, parents = {}, set()
    for row in seq(data["tasks"], "tasks", 1):
        mapping(row, "task", {"id", "parent", "milestone", "issue", "record", "unknown"})
        key = nonblank(row.get("id"), "task.id")
        if key in tasks:
            raise ValueError("Duplicate task in summary")
        for field in row:
            nonblank(row[field], field)
        tasks[key] = row
        if "parent" in row:
            parents.add(row["parent"])
    deps = {k: {row["parent"]} if "parent" in row else set() for k, row in tasks.items()}
    if parents - tasks.keys() or next(cycles(deps), None):
        raise ValueError("Missing parent or cyclic task hierarchy")
    leaves = [row for k, row in tasks.items() if k not in parents]
    for row in leaves:
        if len(row.keys() & {"record", "issue", "unknown"}) != 1:
            raise ValueError("Each leaf needs one record, issue or unknown reason")
    numbers = [row["issue"] for row in leaves if "issue" in row]
    if len(numbers) != len(set(numbers)):
        raise ValueError("Do not count one issue twice")
    forge = Forge(destination(root, args), args.token_env) if args.online and numbers else None
    if forge:
        for number in numbers:
            forge.number(number)
    groups, unknown, seen = {}, [], set()
    for row in leaves:
        parent = row
        while "milestone" not in parent and "parent" in parent:
            parent = tasks[parent["parent"]]
        group = groups.setdefault(parent.get("milestone", "unassigned"), {})
        try:
            if "record" in row:
                item = from_record(args.plan.resolve().parent, row, mode)
            elif "issue" in row and forge:
                item = remote_status(forge.read(row["issue"]))
            else:
                item = {"unknown": row.get("unknown", "Offline: issue not read")}
        except (ValueError, OSError, RecursionError) as exc:
            item = {"unknown": str(exc)}
        if "unknown" in item:
            unknown.append(row["id"])
        if "number" in item:
            ref = digest([item["source"], item["number"]])
            if ref in seen:
                raise ValueError("Duplicate issue across sources")
            seen.add(ref)
        group[row["id"]] = item
    return dict(milestones=groups, excluded_parents=sorted(parents), counted=len(leaves), unknown=unknown,
                network_performed=bool(forge), acceptance_verified=False)


class Uncertain(Exception):
    """A single request may have reached the server. Never repeat it blindly."""


def mutation(forge, args):
    action, number = args.action, args.number
    before = forge.read(number) if number else None
    text = thread = None
    if action == "state":
        if before["state"] == args.state:
            return {"status": "already-present", "issue": before}
        if before["state"] not in ("open", "closed", "progressing"):
            raise ValueError("Unknown workflow state; use the existing tracker")
    else:
        marker = f"<!-- vibe:{args.key} -->"
        text = args.body.replace("\r\n", "\n").strip() + "\n\n" + marker
        if action == "comment":
            existing = list(forge.comments(number))
            thread = digest(existing)
        else:
            existing = list(forge.existing())
        matches = [item for item in existing if marker in item["body"]]
        if matches:
            match = matches[0]
            if (len(matches) != 1 or match["body"] != text
                    or (action == "create" and match["title"] != args.title)):
                raise ValueError("Operation key already used with different or ambiguous content")
            return {"status": "already-present", "receipt": match}
        if action == "create" and any(row["title"].casefold() == args.title.casefold() for row in existing):
            raise ValueError("An issue with this title exists; inspect it before creating another")
    path, method, payload = forge.mutation(action, number, args.title, text, args.state)
    fingerprint = digest([forge.target, action, path, method, payload, before and before["revision"], thread])
    if not args.apply:
        return dict(status="preview", method=method, path=path, payload=payload,
                    current=before, expect=fingerprint)
    if args.expect != fingerprint:
        raise ValueError("Preview changed (source, revision or request); review the latest record")
    try:
        receipt = forge.request(path, method, payload)[0]
        oid = object_id(receipt)
        if action == "comment":
            if content(receipt, "body") != text:
                raise ValueError("Comment response differs")
            posted = next((row for row in forge.comments(number) if row["id"] == oid), None)
            if not posted or posted["body"] != text:
                raise ValueError("Comment readback differs")
            return dict(status="confirmed", written=True, receipt=posted)
        recorded = forge.issue(receipt, number)
        after = forge.read(recorded["number"])
        if after["id"] != oid:
            raise ValueError("Issue identity changed")
        if action == "create":
            if after["title"] != args.title or after["body"] != text:
                raise ValueError("Created issue readback differs")
        elif (after["state"] != args.state or any(
                after[k] != before[k] for k in ("id", "title", "body", "assignees"))):
            raise ValueError("State or ownership changed during write")
        return dict(status="confirmed", written=True, issue=after)
    except (ValueError, OSError) as exc:
        raise Uncertain(f"Write outcome uncertain ({exc}). Read the issue or preview the same key; do not retry blindly.") from None


def run(args):
    root = project_root()
    mode = read_mode(root) or "solo"
    result = dict(schema_version=1, action=args.action, mode=mode, written=False, network_performed=False)
    if args.action == "summary":
        return result | summary(args, root, mode)
    write = args.action in ("create", "comment", "state")
    if write:
        if args.apply and not (args.online and args.expect and args.token_env):
            raise ValueError("--apply needs --online, --token-env and --expect from an online preview")
        if args.expect is not None and not args.apply:
            raise ValueError("--expect requires --apply")
        if args.action != "state":
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}", args.key):
                raise ValueError("Use a stable operation key (letters, digits, dots, hyphens, underscores)")
            if not args.body.strip() or "<!-- vibe:" in args.body or re.search(r"(?m)^\s*/\w", args.body):
                raise ValueError("Use plain text without tracker quick actions or embedded operation keys")
            if args.title is not None:
                nonblank(args.title, "title")
    target = destination(root, args)
    result["source"] = target
    forge = Forge(target, args.token_env if args.online else None)
    if args.number is not None:
        result["number"] = forge.number(args.number, pull=args.action == "pull")
    if not args.online:
        return result | {"status": "offline", "next": "Check the endpoint and use --online to read or preview"}
    result["network_performed"] = True
    if args.action == "read":
        return result | read(forge, args)
    if args.action == "pull":
        return result | {"pull": forge.pull(args.number)}
    return result | mutation(forge, args)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    subs = parser.add_subparsers(dest="action", required=True)
    for action in ("read", "pull", "summary", "create", "comment", "state"):
        cmd = subs.add_parser(action, allow_abbrev=False)
        cmd.add_argument("--provider", choices=tuple(PUBLIC))
        source = cmd.add_mutually_exclusive_group()
        source.add_argument("--repo", help="owner/repo, instead of a Git remote")
        source.add_argument("--remote")
        cmd.add_argument("--api-base", help="Explicit HTTPS API root, including its version and any path prefix")
        cmd.add_argument("--online", action="store_true", help="Read this server; mutations still need --apply")
        cmd.add_argument("--token-env", help="Name of the token environment variable (never its value)")
        cmd.set_defaults(number=None, title=None, state=None)
        if action not in ("create", "summary"):
            cmd.add_argument("number")
        if action == "summary":
            cmd.add_argument("plan", type=Path)
        elif action == "read":
            cmd.add_argument("--since", type=Path)
            cmd.add_argument("--comments", action="store_true")
        elif action != "pull":
            cmd.add_argument("--apply", action="store_true")
            cmd.add_argument("--expect", help="Fingerprint from this exact preview")
            if action == "state":
                cmd.add_argument("state", choices=("open", "closed"))
            else:
                cmd.add_argument("--key", required=True)
                cmd.add_argument("--body", required=True)
                if action == "create":
                    cmd.add_argument("--title", required=True)
    try:
        data = run(parser.parse_args())
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
        return int(bool(data.get("unknown")))
    except Uncertain as exc:
        parser.exit(3, f"error: {exc}\n")
    except (ValueError, OSError, RecursionError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
