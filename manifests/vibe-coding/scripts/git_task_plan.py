#!/usr/bin/env python3
"""Preview independent Git worktrees, or create them at one verified local base."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

from git_collaboration import git, worktrees


def owned_path(value: object) -> str:
    if not isinstance(value, str) or any(
        not part or part in {".", ".."} or part.casefold() == ".git"
        or part.endswith((".", " ")) or re.search(r'[\\:*?"<>|\x00-\x1f]', part)
        for part in value.split("/")
    ):
        raise ValueError(f"Invalid repository-relative write path: {value!r}")
    return value.casefold()


def overlap(left: str, right: str) -> bool:
    return left == right or left.startswith(right + "/") or right.startswith(left + "/")


def task_branch(slug: str) -> str:
    if (not isinstance(slug, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", slug)
            or re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", slug)):
        raise ValueError(f"Invalid or duplicate task id: {slug!r}")
    return f"task/{slug}"


def prepare(root: Path, worktree_root: Path, source: Path) -> tuple[Path, dict]:
    payload = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or set(payload) != {"base", "tasks"}:
        raise ValueError("Plan needs exactly base and tasks")
    base, tasks = payload["base"], payload["tasks"]
    if not isinstance(base, str) or not base or base.startswith("-"):
        raise ValueError("base must name an existing local branch")
    root = Path(git(root.resolve(), "rev-parse", "--show-toplevel")).resolve()
    refs = git(root, "for-each-ref", "--format=%(refname)%00%(objectname)", "refs/heads/")
    branches = {ref.removeprefix("refs/heads/"): sha
                for ref, sha in (row.split("\0") for row in refs.splitlines())}
    if base not in branches:
        raise ValueError("base must name an existing local branch")
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks must be a non-empty array")
    parent = worktree_root.absolute()
    if not parent.is_dir() or parent.resolve() != parent:
        raise ValueError("worktree root must be an existing directory without symlinks")
    common_dir = Path(git(root, "rev-parse", "--git-common-dir"))
    protected = [*(Path(row["path"]).resolve() for row in worktrees(root)),
                 (root / common_dir).resolve()]
    claims: list[tuple[str, str]] = []
    plans, ids = [], set()
    for item in tasks:
        if not isinstance(item, dict) or set(item) != {"id", "writes"}:
            raise ValueError("Each independent task needs exactly id and writes")
        slug, paths = item["id"], item["writes"]
        branch = task_branch(slug)
        if slug in ids:
            raise ValueError(f"Invalid or duplicate task id: {slug!r}")
        ids.add(slug)
        if not isinstance(paths, list) or not paths:
            raise ValueError(f"{slug}: writes must be a non-empty array")
        for path in paths:
            key = owned_path(path)
            for claimed, owner in claims:
                if overlap(key, claimed):
                    raise ValueError(f"{slug}: {path!r} overlaps {owner}'s claimed path {claimed!r}")
            claims.append((key, slug))
        if any(overlap(branch, name.casefold()) for name in branches):
            raise ValueError(f"{branch} already exists or conflicts; inspect it instead of resetting it")
        destination = parent / slug
        if (destination.exists() or destination.is_symlink()
                or any(destination == entry or destination in entry.parents or entry in destination.parents
                       for entry in protected)):
            raise ValueError(f"Worktree path already exists or overlaps a worktree/Git data: {destination}")
        plans.append({"id": slug, "branch": branch, "worktree": str(destination), "writes": paths})
    return root, {"base": base, "base_sha": branches[base], "tasks": plans, "created": []}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--worktree-root", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Create the planned local branches and worktrees")
    parser.add_argument("--expect-base", help="Full base SHA from the preview; required with --apply")
    args = parser.parse_args()
    report: dict = {"created": []}
    try:
        root, report = prepare(args.root, args.worktree_root, args.plan)
        if args.apply:
            if report["base_sha"] != args.expect_base:
                raise ValueError("--apply requires an unchanged full --expect-base from the preview")
            # Checkout hooks are not part of this branching operation. Tracked
            # checkout/attribute filters are still the project's ordinary Git configuration.
            with tempfile.TemporaryDirectory(prefix="vibe-empty-hooks-") as hooks:
                for task in report["tasks"]:
                    git(root, "-c", f"core.hooksPath={hooks}", "worktree", "add", "--no-track",
                        "-b", task["branch"], "--", task["worktree"], report["base_sha"])
                    checkout = Path(task["worktree"])
                    if (git(checkout, "rev-parse", "HEAD") != report["base_sha"]
                            or git(checkout, "symbolic-ref", "HEAD") != "refs/heads/" + task["branch"]):
                        raise ValueError(f"{task['id']}: created worktree did not verify")
                    report["created"].append(task["id"])
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        report["error"] = str(exc)
        if args.apply:
            report["recovery"] = "Inspect branches/worktrees before any retry; nothing was reset or removed."
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
