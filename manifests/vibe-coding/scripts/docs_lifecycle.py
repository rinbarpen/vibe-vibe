#!/usr/bin/env python3
"""Read-only validation for an explicitly selected documentation inventory."""

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys


MODES = {"active", "superseded", "archived"}
ROUTES = {"vibe-coding", "auto-research", "writing", "office"}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DIGEST = re.compile(r"[0-9a-f]{64}")


def iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return dt.date.fromisoformat(value)


def file_inside(root, path):
    if (
        not isinstance(path, str)
        or any(part in {"", ".", ".."} for part in path.split("/"))
        or any(c in path for c in '\\:*?"<>|')
        or any(ord(c) < 32 for c in path)
    ):
        raise ValueError(f"expected a project-relative file path: {path!r}")
    candidate = root
    for part in path.split("/"):
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError(f"symlink is not a stable source: {path}")
    if not candidate.is_file():
        raise ValueError(f"file not found: {path}")
    return candidate


def matches_digest(path, expected):
    if not isinstance(expected, str) or DIGEST.fullmatch(expected) is None:
        raise ValueError("expected lowercase SHA-256")
    return hashlib.sha256(path.read_bytes()).hexdigest() == expected


def check(root, inventory, today):
    if (
        not isinstance(inventory, dict)
        or type(inventory.get("schema_version")) is not int
        or inventory["schema_version"] != 1
        or not isinstance(inventory.get("documents"), list)
        or not inventory["documents"]
    ):
        raise ValueError("expected schema_version 1 and a nonempty documents list")

    ids, paths, report = {}, set(), []
    for index, row in enumerate(inventory["documents"], 1):
        issues = []
        if not isinstance(row, dict):
            report.append({"id": f"#{index}", "state": "invalid", "issues": ["expected object"]})
            continue
        doc_id, status = row.get("id"), row.get("status")
        if not isinstance(doc_id, str) or SLUG.fullmatch(doc_id) is None:
            issues.append("invalid document id")
        elif doc_id in ids:
            issues.append("duplicate document id")
        else:
            ids[doc_id] = row
        state = status if isinstance(status, str) and status in MODES else "invalid"
        if state == "invalid":
            issues.append("invalid status")
        if not isinstance(row.get("route"), str) or row["route"] not in ROUTES:
            issues.append("invalid writing route")
        if not isinstance(row.get("owner"), str) or not row["owner"].strip():
            issues.append("owner is required")

        path, resolved = row.get("path"), None
        try:
            resolved = file_inside(root, path)
            if path.casefold() in paths:
                issues.append("duplicate document path")
            paths.add(path.casefold())
        except (ValueError, OSError) as exc:
            issues.append(str(exc))
        if state == "active":
            try:
                reviewed = iso_date(row.get("last_reviewed"))
                due = iso_date(row.get("review_by"))
                if not reviewed <= today or due < reviewed:
                    issues.append("expected last_reviewed <= today and review_by >= last_reviewed")
                if today > due:
                    issues.append(f"review overdue since {due}")
            except ValueError as exc:
                issues.append(f"review dates: {exc}")
            dependencies = row.get("reviewed_sources", {})
            if not isinstance(dependencies, dict):
                issues.append("reviewed_sources must be a path-to-SHA-256 object")
            else:
                for source, digest in sorted(dependencies.items()):
                    try:
                        if not matches_digest(file_inside(root, source), digest):
                            issues.append(f"reviewed source changed: {source}")
                    except (ValueError, OSError) as exc:
                        issues.append(f"reviewed source {source}: {exc}")
            if "replaced_by" in row:
                issues.append("active document may not have replaced_by")
        if state in {"superseded", "archived"}:
            if not isinstance(row.get("reason"), str) or not row["reason"].strip():
                issues.append("archive reason is required")
            try:
                if iso_date(row.get("retired_on")) > today:
                    issues.append("retired_on is in the future")
            except ValueError as exc:
                issues.append(f"retired_on: {exc}")
            try:
                if resolved is not None and not matches_digest(resolved, row.get("sha256")):
                    issues.append("archived document bytes changed")
            except (ValueError, OSError) as exc:
                issues.append(f"archive SHA-256: {exc}")
            if state == "superseded" and "replaced_by" not in row:
                issues.append("superseded document requires replaced_by")
        entry = {
            "id": doc_id if isinstance(doc_id, str) else f"#{index}",
            "path": path,
            "owner": row.get("owner"),
            "route": row.get("route"),
            "state": state,
            "issues": issues,
        }
        if "replaced_by" in row:
            entry["replaced_by"] = row["replaced_by"]
        report.append(entry)
    for row in report:
        if "replaced_by" not in row:
            continue
        target = row["replaced_by"]
        visited = {row["id"]}
        while True:
            if not isinstance(target, str) or target not in ids:
                row["issues"].append(f"unknown replacement: {target!r}")
                break
            if target in visited:
                row["issues"].append(f"replacement cycle at {target}")
                break
            visited.add(target)
            replacement = ids[target]
            if replacement.get("status") == "active":
                row["current"] = target
                break
            if "replaced_by" not in replacement:
                row["issues"].append(f"replacement chain ends at non-active document: {target}")
                break
            target = replacement["replaced_by"]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--inventory", required=True, help="Project-relative JSON inventory.")
    parser.add_argument("--as-of", default=dt.date.today().isoformat())
    parser.add_argument("--json", action="store_true", help="Emit the full machine-readable report.")
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        today = iso_date(args.as_of)
        inventory = json.loads(file_inside(root, args.inventory).read_text(encoding="utf-8"))
        report = check(root, inventory, today)
    except (ValueError, OSError) as exc:
        print(f"invalid inventory: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"as_of": today.isoformat(), "documents": report}, ensure_ascii=False, indent=2))
    else:
        for row in report:
            current = f" -> {row['current']}" if "current" in row else ""
            print(f"{row['id']} [{row['state']}]{current}: {', '.join(row['issues']) or 'OK'}")
    return int(any(row["issues"] for row in report))


if __name__ == "__main__":
    sys.exit(main())
