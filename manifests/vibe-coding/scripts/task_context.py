#!/usr/bin/env python3
"""Opt-in task snapshots. Only checkpoint --output creates a file."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from collaboration_mode import MODES, project_root, read_mode
from git_collaboration import InspectionError, git

STATES = ("open", "working", "review", "done", "cancelled")
LISTS = ("done", "evidence", "pending", "decision", "contract", "blocked", "dependency")
TEXT = ("task", "goal", "acceptance", "next")


def nonempty(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected non-empty text")
    return value


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate field: {key}")
        result[key] = value
    return result


def validate(record):
    fields = {*TEXT, *LISTS, "schema_version", "source", "revision", "owner", "state", "mode", "git"}
    if not isinstance(record, dict) or set(record) != fields:
        raise ValueError("Expected a task checkpoint, not a delivery record or instructions")
    if type(record["schema_version"]) is not int or record["schema_version"] != 1:
        raise ValueError("Unsupported checkpoint version")
    if record["state"] not in STATES or record["mode"] not in MODES:
        raise ValueError("Invalid task state or recorded mode")
    for key in TEXT:
        nonempty(record[key])
    for key in ("source", "revision", "owner"):
        if record[key] is not None:
            nonempty(record[key])
    for key in LISTS:
        if not isinstance(record[key], list):
            raise ValueError(f"{key} must be a list")
        for value in record[key]:
            nonempty(value)
    if record["state"] == "done" and (not record["evidence"] or record["blocked"] or record["pending"]):
        raise ValueError("done needs evidence and no remaining blockers or pending work")
    info = record["git"]
    if info is not None:
        if not isinstance(info, dict) or set(info) != {"branch", "head", "dirty"} or type(info["dirty"]) is not bool:
            raise ValueError("Invalid Git snapshot")
        if info["branch"] is not None:
            nonempty(info["branch"])
        if info["head"] is not None and not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", nonempty(info["head"])):
            raise ValueError("Expected full commit SHA")
    return record


def read(path):
    return validate(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique))


def checkout(root):
    if not root.is_dir():
        raise ValueError(f"Missing project directory: {root}")
    if not (root / ".git").exists():
        return None  # Never pick up the parent repo for an uninitialized project.
    return {
        "branch": git(root, "symbolic-ref", "--short", "-q", "HEAD", allowed=(0, 1)) or None,
        "head": git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}", allowed=(0, 1)) or None,
        "dirty": bool(git(root, "status", "--porcelain=v1", "-z")),
    }


def git_delta(root, old, now):
    """Do not assume that an unchanged commit covers uncommitted work."""
    result = {"history": "unknown", "changed_paths": None}
    if not old or not now:
        return result
    result["branch_changed"] = old["branch"] != now["branch"]
    result["uncommitted"] = old["dirty"] or now["dirty"]
    base, head = old["head"], now["head"]
    if not base or not head:
        return result
    if head == base:
        result.update(history="same", changed_paths=[])
    elif (git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}", allowed=(0, 1)) == base
          and git(root, "rev-parse", "--verify", "--quiet", head + "^{commit}", allowed=(0, 1)) == head):
        changes = git(root, "diff", "--no-ext-diff", "--no-textconv", "--no-renames",
                      "--name-only", "-z", base, head, "--")
        ancestor = git(root, "merge-base", base, head, allowed=(0, 1))
        result.update(history="advanced" if ancestor == base else "history-changed",
                      changed_paths=changes.rstrip("\0").split("\0") if changes else [])
    else:
        result["history"] = "missing-base"
    return result


def report(root, record, mode, now, prior=None):
    delta = git_delta(root, record["git"], now)
    if prior and prior["task"] != record["task"]:
        raise ValueError("--since must reference the same task")
    differences = None
    if prior:
        fields = (*TEXT, *LISTS, "source", "revision", "owner", "state", "mode")
        differences = {k: {"before": prior[k], "after": record[k]} for k in fields
                       if record[k] != prior[k]}
        differences["git"] = git_delta(root, prior["git"], record["git"])
    reasons = []
    if record["mode"] != mode:
        reasons.append("mode-mismatch")
    if delta["history"] != "same":
        reasons.append(delta["history"])
    if delta.get("branch_changed"):
        reasons.append("branch-changed")
    if delta.get("uncommitted"):
        reasons.append("uncommitted")
    if differences and differences.keys() & {
        "goal", "acceptance", "source", "revision", "owner", "dependency", "decision", "contract"
    }:
        reasons.append("task-changed")
    if prior and (prior["git"] != record["git"] or prior["mode"] != record["mode"]):
        reasons.append("snapshot-changed")
    if record["blocked"]:
        reasons.append("blocked")
    terminal = record["state"] in ("done", "cancelled")
    return {"task": record["task"], "project_mode": mode, "record": record, "current_git": now,
            "git_delta": delta, "task_delta": differences, "review": reasons,
            "next_step": "inspect-only" if terminal else "reconcile" if reasons else "resume",
            "evidence_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--root", type=Path, default=project_root())
    commands = parser.add_subparsers(dest="command", required=True)
    save = commands.add_parser("checkpoint", help="Print a snapshot or create one new file")
    for key in TEXT:
        save.add_argument("--" + key, required=True, type=nonempty)
    for key in LISTS:
        save.add_argument("--" + key, action="append", default=[], type=nonempty)
    save.add_argument("--state", choices=STATES, default="working")
    save.add_argument("--owner", type=nonempty, help="Owner as reported by the task source, not an assignment")
    save.add_argument("--revision", type=nonempty)
    save.add_argument("--source", type=nonempty)
    save.add_argument("--output", type=Path, help="New file in an existing directory")
    commands.add_parser("resume", help="Inspect a checkpoint without running any saved text").add_argument("file", type=Path)
    sync = commands.add_parser("sync", help="Compare supplied snapshots with local Git, without fetching")
    sync.add_argument("files", type=Path, nargs="+")
    sync.add_argument("--since", type=Path, help="Prior snapshot of the same task (one task only)")
    args = parser.parse_args()
    try:
        root = args.root.resolve()
        mode = read_mode(root) or "solo"
        now = checkout(root)
        if args.command == "checkpoint":
            record = {key: getattr(args, key) for key in (*TEXT, *LISTS, "source", "revision", "owner", "state")}
            value = validate(dict(record, schema_version=1, git=now, mode=mode))
        elif args.command == "resume":
            value = report(root, read(args.file), mode, now)
        else:
            if args.since and len(args.files) != 1:
                raise ValueError("--since requires exactly one current checkpoint")
            prior = read(args.since) if args.since else None
            records = [read(path) for path in args.files]
            if len({row["task"] for row in records}) != len(records):
                raise ValueError("Supply one current checkpoint per task; use --since for a previous snapshot")
            value = {"scope": "supplied-checkpoints-only", "tasks": [
                report(root, row, mode, now, prior) for row in records]}
        payload = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
        if args.command == "checkpoint" and args.output:
            with args.output.open("x", encoding="utf-8") as f:
                f.write(payload)
            print(args.output)
        else:
            sys.stdout.write(payload)
    except (ValueError, OSError, InspectionError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
