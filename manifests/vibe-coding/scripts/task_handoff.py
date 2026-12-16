#!/usr/bin/env python3
"""One coordinator's local responsibility record, not a distributed task lock."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from collaboration_mode import project_root, read_mode
from task_context import checkout, nonempty, read, unique, validate

# The position of each event is its one-based revision. Keep old receipts even
# after a later handoff; replaying an acceptance must never restore an old owner.
FIELDS = {
    "register": ("checkpoint", "scope"),
    "claim": (),
    "refresh": ("checkpoint",),
    "offer": ("id", "to", "unshared"),
    "reassign": ("id", "to", "unshared", "reason"),
    "accept": ("id", "verified"),
    "decline": ("id", "reason"),
    "withdraw": ("id", "reason"),
    "cancel": ("reason", "recovery"),
    "recover": ("reason", "recovery"),
}
RECOVERY = ("pending", "restored", "unneeded")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replay(events, mode):
    """Derive responsibility separately from checkpoint progress and evidence."""
    require(isinstance(events, list) and events, "Missing event history")
    owner = pending = recovery = None
    used = set()
    for rev, event in enumerate(events, 1):
        require(isinstance(event, dict), "Invalid event")
        action = nonempty(event.get("action"))
        require(action in FIELDS and (action == "register") == (rev == 1), "Invalid event order")
        fields = {"action", "actor", *FIELDS[action]}
        if "checkpoint" in fields:
            fields.add("artifact")
        require(set(event) == fields, "Invalid fields in " + action)
        for key in fields - {"checkpoint"}:
            require(nonempty(event[key]).strip() == event[key], "Unexpected surrounding whitespace")
        actor = event["actor"]
        if "recovery" in fields:
            require(event["recovery"] in RECOVERY, "Unknown recovery status")
        if rev == 1:
            coordinator, scope = actor, event["scope"]
        else:
            if action == "recover":
                require(recovery == "pending" and actor == coordinator and event["recovery"] != "pending",
                        "Only the coordinator can resolve pending recovery")
                recovery = event["recovery"]
                continue
            require(not recovery and checkpoint["state"] != "done", "Task is closed")

        if action in ("register", "refresh"):
            new = validate(event["checkpoint"])
            require(new["mode"] == mode, "Checkpoint mode conflicts with project")
            require(new["owner"] in (None, owner), "Checkpoint cannot assign an owner")
            require(new["state"] != "cancelled", "Use cancel with a recovery decision")
            if action == "register":
                require(new["state"] != "done", "Cannot register a completed task")
            else:
                require(actor == owner and new["task"] == checkpoint["task"],
                        "Only the owner can refresh this task")
            if new["git"]:
                require(new["git"]["head"] == event["artifact"] and not new["git"]["dirty"],
                        "Need a clean, committed checkpoint")
            checkpoint, artifact, pending = new, event["artifact"], None
        elif action == "claim":
            require(owner is None, f"Already assigned to {owner}")
            owner = actor
        elif action in ("offer", "reassign"):
            require(owner and event["to"] != owner, "Need an owner and a different recipient")
            require(event["id"] not in used, "Use a new handoff ID")
            if action == "offer":
                require(actor == owner and not pending, "Only the owner can offer; resolve pending offer first")
            else:
                require(actor == coordinator, "Only the registered coordinator can propose an exception")
            used.add(event["id"])
            pending = dict(event, revision=rev, previous_owner=owner, artifact=artifact)
        elif action in ("accept", "decline", "withdraw"):
            require(pending and event["id"] == pending["id"], "No matching pending handoff")
            expected = pending["actor"] if action == "withdraw" else pending["to"]
            require(actor == expected, f"{action} requires {expected}")
            if action == "accept":
                owner = actor
            pending = None
        elif action == "cancel":
            require(actor == coordinator, "Cancellation requires the coordinator")
            pending, recovery = None, event["recovery"]
    return dict(task=checkpoint["task"], revision=rev, coordinator=coordinator, scope=scope,
                owner=owner, pending=pending, recovery=recovery, artifact=artifact,
                state="cancelled" if recovery else checkpoint["state"], checkpoint=checkpoint)


def load(path, mode):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    require(isinstance(data, dict) and set(data) == {"schema_version", "events"}
            and type(data["schema_version"]) is int and data["schema_version"] == 1,
            "Expected a version 1 responsibility record")
    return data, replay(data["events"], mode)


def check_version(root, state):
    current = checkout(root)
    saved = state["checkpoint"]["git"]
    if current or saved:
        require(current and saved and current["head"] == state["artifact"] and not current["dirty"],
                "Git baseline differs or is uncommitted; review changes and refresh first")


def update(root, path, mode, args):
    action = args.action
    if action == "register":
        require(not path.exists(), "Record already exists; inspect status")
        data = {"schema_version": 1, "events": []}
    else:
        data, current = load(path, mode)
        if action == "accept" and 0 < args.rev < current["revision"]:
            receipt = data["events"][args.rev]
            if (receipt["action"] == "accept" and receipt["id"] == args.id
                    and receipt["actor"] == args.actor):
                return dict(current, replayed_acceptance=args.rev + 1)
        require(args.rev == current["revision"],
                f"Stale revision; inspect status (revision {current['revision']}, owner {current['owner']})")
    event = {key: getattr(args, key) for key in ("action", "actor", *FIELDS[action])}
    if "checkpoint" in event:
        checkpoint = read(Path(args.checkpoint))
        event["checkpoint"] = checkpoint
        head = checkpoint["git"] and checkpoint["git"]["head"]
        require(not head or args.artifact in (None, head), "Artifact must match checkpoint commit")
        event["artifact"] = head or args.artifact
        require(event["artifact"], "Non-Git work requires --artifact VERSION")
    data["events"].append(event)
    expected = replay(data["events"], mode)
    if action in ("register", "refresh", "claim", "offer", "reassign", "accept"):
        check_version(root, expected)
    require(read_mode(root) == mode, "Project setting changed; inspect before proceeding")
    # Publish one complete record. The separate lock stays held through readback.
    temp = path.with_name(path.name + ".tmp")
    with temp.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)
    stored, actual = load(path, mode)
    require(stored == data and actual == expected, "Write result uncertain; inspect status before retrying")
    return actual


def execute(args):
    root, path = project_root(), args.record
    mode = read_mode(root)
    require(mode in ("team", "cross-team"), "Solo: use task_context.py; no team responsibility changes")
    require(path.suffix == ".json" and not path.is_symlink(), "Use a regular .json record")
    if args.action == "status":
        data, state = load(path, mode)
        return dict(state, events=data["events"])
    lock = path.with_name(path.name + ".lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise ValueError("Record busy; inspect status and confirm writer has finished") from None
    try:
        return update(root, path, mode, args)
    finally:
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="Designated coordinator's single local JSON file for this task")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status", help="Read current state and event receipts without writing")
    for name, fields in FIELDS.items():
        sub = commands.add_parser(name, allow_abbrev=False)
        sub.add_argument("--actor", required=True, help="Confirmed identity, not authentication")
        if name != "register":
            sub.add_argument("--rev", required=True, type=int, help="Expected current record revision")
        if "checkpoint" in fields:
            sub.add_argument("--artifact", help="Versioned artifact reference for non-Git work")
        for field in fields:
            sub.add_argument("--" + field, required=True, choices=RECOVERY if field == "recovery" else None)
    try:
        print(json.dumps(execute(parser.parse_args()), ensure_ascii=False, indent=2))
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
