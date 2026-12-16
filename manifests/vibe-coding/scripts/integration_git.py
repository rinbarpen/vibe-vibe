#!/usr/bin/env python3
"""Prepare an isolated local integration candidate. Never push or alter the source branches."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from architecture_delivery import nonblank, obj
from collaboration_data import commit, digest, labels
from collaboration_mode import MODE_FILE, project_root, read_mode
from git_collaboration import git, worktrees
from git_task_plan import overlap


def branches(root):
    if any(key in os.environ for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")):
        raise ValueError("Unset Git worktree/index overrides before local integration")
    if not (root / ".git").exists() or Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root:
        raise ValueError("Integration needs the project's own Git repository")
    lines = git(root, "for-each-ref", "--format=%(refname)%00%(objectname)", "refs/heads/")
    return {name.removeprefix("refs/heads/"): commit(sha)
            for name, sha in (line.split("\0") for line in lines.splitlines())}


def ancestor(root, older, newer):
    return git(root, "--no-replace-objects", "merge-base", older, newer, allowed=(0, 1)) == older


def mode_changed(root, base, tip):
    return bool(git(root, "--no-replace-objects", "diff", "--no-ext-diff", "--no-textconv",
                    "--name-only", base, tip, "--", MODE_FILE))


def branch_names(root, target, candidate, sources):
    if not sources:
        raise ValueError("Name at least one local source")
    names = [target, candidate, *sources.values()]
    if len(set(b.casefold() for b in names)) != len(names):
        raise ValueError("Use distinct target, candidate and source branches")
    for name in names:
        if name.startswith("-") or git(root, "check-ref-format", "--branch", name) != name:
            raise ValueError("Use a literal local branch name")


def clean_problem(path):
    if not path.is_dir():
        return "missing worktree"
    if git(path, "status", "--porcelain=v1", "-z", "--untracked-files=normal", "--ignore-submodules=none"):
        return "uncommitted changes"
    directory = Path(git(path, "rev-parse", "--absolute-git-dir"))
    if any((directory / name).exists() for name in (
            "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply", "rebase-merge", "sequencer", "BISECT_START")):
        return "unfinished Git operation"
    return None


def prepare_plan(root, args):
    refs = branches(root)
    sources = {}
    for pair in args.source:
        task, sep, branch = pair.partition("=")
        if not sep or task in sources:
            raise ValueError("--source needs a unique task=branch")
        sources[nonblank(task, "task")] = nonblank(branch, "source branch")
    branch_names(root, args.target, args.candidate, sources)
    if any(overlap(args.candidate.casefold(), name.casefold()) for name in refs):
        raise ValueError("Candidate branch exists or conflicts; inspect it rather than resetting it")
    if {args.target, *sources.values()} - refs.keys():
        raise ValueError("Target and all sources must exist locally")
    dest = Path(os.path.abspath(args.worktree))
    protected = [(root / git(root, "rev-parse", "--git-common-dir")).resolve()]
    protected.extend(Path(w["path"]).resolve() for w in worktrees(root))
    if (dest.is_symlink() or dest.exists() or not dest.parent.is_dir() or dest.resolve() != dest
            or any(p == dest or p in dest.parents or dest in p.parents for p in protected)):
        raise ValueError("Use a new path under an existing directory outside worktrees and Git data")
    base = refs[args.target]
    versions = {task: refs[name] for task, name in sources.items()}
    for tip in versions.values():
        fork = git(root, "--no-replace-objects", "merge-base", base, tip, allowed=(0, 1))
        if not fork:
            raise ValueError("Source and target have no known common base")
        if mode_changed(root, fork, tip):
            raise ValueError("Separate changes to VIBE_COLLABORATION from task integration")
    if all(ancestor(root, tip, base) for tip in versions.values()):
        raise ValueError("All source tips are already in the target")
    data = dict(mode=read_mode(root) or "solo", root=str(root), worktree=str(dest),
                git=dict(target=args.target, base=base, branch=args.candidate, sources=sources),
                versions=versions, order=list(sources))
    return dict(data, expect=digest(data), status="preview")


def prepare(root, plan):
    git_plan, dest = plan["git"], Path(plan["worktree"])
    plan.update(status="incomplete", included=[])
    try:
        git(root, "worktree", "add", "--no-track", "-b", git_plan["branch"], "--", str(dest), git_plan["base"])
        for key in plan["order"]:
            if git(dest, "symbolic-ref", "HEAD") != "refs/heads/" + git_plan["branch"] or clean_problem(dest):
                raise ValueError("Candidate worktree changed")
            tip = plan["versions"][key]
            if not ancestor(dest, tip, "HEAD"):
                git(dest, "--no-replace-objects", "merge", "--no-ff", "--no-edit",
                    "--no-autostash", "--no-overwrite-ignore", tip)
            if not ancestor(dest, tip, "HEAD"):
                raise ValueError("Source tip not present after merge")
            plan["included"].append(key)
        refs = branches(root)
        candidate = git(dest, "rev-parse", "HEAD")
        if (clean_problem(dest) or refs.get(git_plan["branch"]) != candidate
                or refs.get(git_plan["target"]) != git_plan["base"]
                or any(refs.get(name) != plan["versions"][key] for key, name in git_plan["sources"].items())):
            raise ValueError("Repository changed during preparation; recheck the candidate")
        plan.update(status="prepared", candidate=candidate)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        plan.update(error=str(exc), recovery="Inspect the named worktree and branch. Resolve and retest "
                    "or abort only its pending merge. Prior merges are retained; no resets or retries.")
    return plan


def inspect_landing(root, plan):
    """Check the exact combination and the checked-out destination, not just branch names."""
    config = obj(plan["git"], {"target", "base", "branch", "sources"}, "git")
    target = nonblank(config["target"], "target")
    branch = nonblank(config["branch"], "branch")
    sources = labels(config["sources"], "git.sources")
    base, candidate = commit(config["base"]), commit(plan["candidate"])
    refs = branches(root)
    branch_names(root, target, branch, sources)
    problems = []
    if base == candidate:
        raise ValueError("Expected a candidate distinct from the base")
    if sources.keys() - plan["components"].keys():
        raise ValueError("Every source must be a declared component")
    current = refs.get(target)
    if refs.get(branch) != candidate:
        problems.append("candidate moved or missing")
    if current != base:
        problems.append("target moved or missing")
    if git(root, "symbolic-ref", "-q", "HEAD", allowed=(0, 1)) != "refs/heads/" + target:
        problems.append("check out the target here before landing")
    included = False
    if refs.get(branch) == candidate:
        if current:
            included = ancestor(root, candidate, current)
        if current == base and not ancestor(root, base, candidate):
            problems.append("candidate is not a fast-forward of the target")
        if current == base and mode_changed(root, base, candidate):
            problems.append("candidate changes VIBE_COLLABORATION")
    for key, source in sources.items():
        tip = commit(plan["components"][key]["version"])
        if refs.get(source) != tip:
            problems.append(f"{key}: source moved or missing")
        elif refs.get(branch) == candidate and not ancestor(root, tip, candidate):
            problems.append(f"{key}: source not integrated")
    guarded = {target, branch, *sources.values()}
    for tree in worktrees(root):
        if tree.get("branch") in guarded:
            if reason := clean_problem(Path(tree["path"])):
                problems.append(f"{tree['branch']}: {reason}")
    return dict(problems=problems, current_target=current, candidate_in_target=included,
                method="local-fast-forward", remote_performed=False)


def land(root, plan):
    config = plan["git"]
    candidate = plan["candidate"]
    try:
        # Repeat immediately before updating. Pass the reviewed SHA, never a moving ref.
        if inspect_landing(root, plan)["problems"]:
            raise ValueError("Git state changed; preview again")
        git(root, "--no-replace-objects", "merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", candidate)
        if (git(root, "symbolic-ref", "HEAD") != "refs/heads/" + config["target"]
                or git(root, "rev-parse", "HEAD") != candidate or clean_problem(root)
                or not ancestor(root, config["base"], candidate)):
            raise ValueError("Recheck the target and working tree")
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        return dict(status="unconfirmed", error=str(exc),
                    recovery="Inspect HEAD, target, worktree and merge state before retry or revert.")
    return dict(status="merged", before=config["base"], after=candidate, branch=config["target"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--target", required=True)
    parser.add_argument("--candidate", required=True, help="New, dedicated integration branch")
    parser.add_argument("--worktree", required=True, type=Path)
    parser.add_argument("--source", required=True, action="append", help="Task=branch, in integration order")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--expect")
    args = parser.parse_args()
    try:
        root = project_root()
        plan = prepare_plan(root, args)
        if args.apply:
            if args.expect != plan["expect"]:
                raise ValueError("Use --expect with the current preview fingerprint")
            prepare(root, plan)
        elif args.expect:
            raise ValueError("--expect requires --apply")
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return int(plan["status"] == "incomplete")
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
