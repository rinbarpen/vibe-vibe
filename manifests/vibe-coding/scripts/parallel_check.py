#!/usr/bin/env python3
"""Read-only parallel planning. No remote, team roster or task store required."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

sys.dont_write_bytecode = True
from architecture_delivery import nonblank, obj, overlap, package_graph, path_parts, plan_waves, seq, values
from collaboration_data import labels, load, mapping, version
from collaboration_mode import project_root, read_mode
from git_collaboration import worktrees
from git_task_plan import task_branch


def graph(data):
    """Keep the two existing input formats strict; neither implies actual acceptance."""
    mapping(data, "plan")
    if "packages" in data:
        version(data)
        packages, needs, writes, locks = package_graph(data)
        return packages, needs, writes, locks, data["parallelism"]
    legacy = "base" in data
    if legacy:
        obj(data, {"base", "tasks"}, "Git task plan")
        if nonblank(data["base"], "base").startswith("-"):
            raise ValueError("Invalid Git base")
    else:
        version(data)
        mapping(data, "plan", {"schema_version", "parallelism", "tasks", "facts"})
    rows = seq(data.get("tasks"), "tasks", 1)
    cap = len(rows) if legacy else data.get("parallelism")
    if type(cap) is not int or cap < 1:
        raise ValueError("parallelism: expected positive integer")

    tasks, needs, writes, locks = {}, {}, {}, {}
    for row in rows:
        if legacy:
            obj(row, {"id", "writes"}, "Git task")
            row = dict(row, branch=task_branch(row["id"]))
        mapping(row, "task", {"id", "owner", "after", "writes", "locks", "branch", "requires", "changes"})
        name = nonblank(row.get("id"), "task.id")
        if name in tasks:
            raise ValueError(f"Duplicate task: {name}")
        for field in ("owner", "branch"):
            if field in row:
                nonblank(row[field], f"{name}.{field}")
        for field in ("requires", "changes"):
            labels(row.get(field, {}), f"{name}.{field}")
        needs[name] = set(values(row.get("after", []), f"{name}.after"))
        locks[name] = set(values(row.get("locks", []), f"{name}.locks"))
        writes[name] = values(row.get("writes"), f"{name}.writes", path_parts, int(legacy))
        tasks[name] = row
    return tasks, needs, writes, locks, cap


def observations(raw, tasks):
    mapping(raw, "facts", {"accepted", "active", "cancelled", "occupied", "contracts", "blocked"})
    accepted = labels(raw.get("accepted", {}), "accepted")
    active = set(values(raw.get("active", []), "active"))
    cancelled = set(values(raw.get("cancelled", []), "cancelled"))
    if unknown := (accepted.keys() | active | cancelled) - tasks.keys():
        raise ValueError(f"Unknown task in facts: {sorted(unknown)}")
    if active & cancelled or accepted.keys() & (active | cancelled):
        raise ValueError("A task cannot have multiple states")
    occupied = labels(raw.get("occupied", {}), "occupied")
    contracts = mapping(raw.get("contracts", {}), "contracts")
    for key, record in contracts.items():
        obj(record, {"version", "evidence"}, key)
        nonblank(record["version"], key)
        nonblank(record["evidence"], key)
    holds = mapping(raw.get("blocked", {}), "blocked", tasks.keys() - accepted.keys() - cancelled)
    for name, reasons in holds.items():
        values(reasons, f"blocked.{name}", minimum=1)
    return accepted, active, cancelled, occupied, contracts, holds


def cycles(deps):
    """Trace closed paths without labelling downstream tasks as cycle members."""
    visited, path, positions = set(), [], {}
    for start in sorted(deps):
        if start in visited:
            continue
        stack = [iter([start])]
        while stack:
            name = next(stack[-1], None)
            if name is None:
                stack.pop()
                if path:
                    visited.add(path[-1])
                    del positions[path.pop()]
            elif name in positions:
                yield path[positions[name]:] + [name]
            elif name not in visited:
                positions[name] = len(path)
                path.append(name)
                stack.append(iter(sorted(deps[name])))


def depends(deps, name, upstream):
    seen, pending = set(), [name]
    while pending:
        node = pending.pop()
        if node == upstream:
            return True
        if node not in seen:
            seen.add(node)
            pending.extend(deps[node])
    return False


def contention(a, b, tasks, writes, locks):
    """These conflicts can be resolved by scheduling the work in separate waves."""
    left, right = tasks[a], tasks[b]
    for i, first in enumerate(writes[a]):
        for j, second in enumerate(writes[b]):
            if overlap(first, second):
                yield dict(kind="path", paths=[left["writes"][i], right["writes"][j]])
    if writes[a] and writes[b] and "branch" in left and "branch" in right and overlap(
            left["branch"].casefold().split("/"), right["branch"].casefold().split("/")):
        yield dict(kind="branch", branches=[left["branch"], right["branch"]])
    for key in sorted(locks[a] & locks[b]):
        yield dict(kind="resource", resource=key)


def contract_conflicts(a, b, tasks, deps, hold):
    """Never choose an order for competing definitions by sorting task IDs."""
    left, right = tasks[a], tasks[b]
    left_changes = left.get("changes", {}).keys()
    right_changes = right.get("changes", {}).keys()
    shared = (left_changes & right_changes | left_changes & right.get("requires", {}).keys()
              | right_changes & left.get("requires", {}).keys())
    if not shared:
        return
    a_follows_b = depends(deps, a, b)
    if a_follows_b or depends(deps, b, a):
        before, after = (b, a) if a_follows_b else (a, b)
        changes = tasks[before].get("changes", {})
        requires = tasks[after].get("requires", {})
        for key in sorted(changes.keys() & requires.keys()):
            # A migration may deliberately pass through several versions. Compare
            # the consumer with the last declared change on its dependency chain.
            if any(key in tasks[mid].get("changes", {}) and depends(deps, after, mid)
                   and depends(deps, mid, before) for mid in deps if mid not in (before, after)):
                continue
            kind = "recheck-after-change" if changes[key] == requires[key] else "incompatible-change"
            hold(after, kind, task=before, contract=key, planned=changes[key], required=requires[key])
        return
    for key in sorted(shared):
        changes = {name: tasks[name]["changes"][key] for name in (a, b) if key in tasks[name].get("changes", {})}
        requires = {name: tasks[name]["requires"][key] for name in (a, b) if key in tasks[name].get("requires", {})}
        yield dict(kind="contract", contract=key, changes=changes, requires=requires)
        hold(a, "resolve-contract-order", task=b, contract=key)
        hold(b, "resolve-contract-order", task=a, contract=key)


def check(data, facts, root, inspect_git=False):
    tasks, needs, writes, locks, cap = graph(data)
    accepted, active, cancelled, occupied, contracts, holds = observations(facts, tasks)
    remaining = tasks.keys() - accepted.keys() - cancelled
    live = sorted(remaining)
    deps = {name: needs[name] & remaining for name in live}
    blocked, conflicts = {}, []
    separate = {name: set() for name in live}

    def hold(name, kind, **detail):
        blocked.setdefault(name, []).append(dict(kind=kind, **detail))

    branches = {}
    if inspect_git:
        if not (root / ".git").exists():
            raise ValueError("--check-worktrees requires a Git project root")
        branches = {w["branch"].casefold(): w["path"] for w in worktrees(root) if "branch" in w}

    for name in live:
        row = tasks[name]
        for previous in sorted(needs[name] - tasks.keys()):
            hold(name, "missing-dependency", task=previous)
        for previous in sorted(needs[name] & cancelled):
            hold(name, "cancelled-dependency", task=previous)
        for previous in sorted(deps[name] & active):
            hold(name, "active-dependency", task=previous)
        if name in active and deps[name] - active:
            hold(name, "started-before-acceptance", tasks=sorted(deps[name] - active))
        for reason in holds.get(name, []):
            hold(name, "declared", reason=reason)
        for key in sorted(locks[name] & occupied.keys()):
            hold(name, "occupied", resource=key, by=occupied[key])
        branch = row.get("branch", "").casefold()
        if writes[name] and branch in branches and name not in active:
            hold(name, "branch-in-use", branch=row["branch"], worktree=branches[branch])
        for path, parts in zip(row["writes"], writes[name]):
            components = path.split("/")
            if ".git" in parts or any(root.joinpath(*components[:i]).is_symlink()
                                      for i in range(1, len(components) + 1)):
                hold(name, "review-path", path=path)
        for key, wanted in sorted(row.get("requires", {}).items()):
            observed = contracts.get(key)
            if not observed or observed["version"] != wanted:
                hold(name, "contract-version", contract=key, required=wanted, observed=observed)

    for chain in cycles(deps):
        for name in chain[:-1]:
            hold(name, "cycle", chain=chain)

    for index, a in enumerate(live):
        for b in live[index + 1:]:
            reasons = list(contention(a, b, tasks, writes, locks))
            reasons.extend(contract_conflicts(a, b, tasks, deps, hold))
            if not reasons:
                continue
            conflicts.append(dict(tasks=[a, b], reasons=reasons))
            separate[a].add(b)
            separate[b].add(a)
            for task, peer in ((a, b), (b, a)):
                if peer in active:
                    hold(task, "active-conflict", task=peer)

    available = cap - len(active)
    if available <= 0:
        for name in sorted(set(live) - active):
            hold(name, "at-capacity")
    # Propagate only to descendants. Independent components remain usable.
    downstream = {name: [] for name in live}
    for name in live:
        for previous in deps[name]:
            downstream[previous].append(name)
    pending = remaining - active - blocked.keys()
    queue = list(blocked)
    while queue:
        previous = queue.pop()
        for name in downstream[previous]:
            if name in pending:
                pending.remove(name)
                queue.append(name)
    for name in sorted(remaining - active - pending - blocked.keys()):
        for previous in sorted(deps[name] - pending):
            hold(name, "blocked-dependency", task=previous)
    waves = plan_waves({n: deps[n] for n in pending}, available, lambda a, b: b in separate[a])
    return {
        "mode": read_mode(root) or "solo", "network_performed": False,
        "status": "partial" if blocked and waves else "waiting" if blocked else "planned",
        "next_batch": waves[0] if waves else [], "waves": waves,
        "await_acceptance": {n: sorted(deps[n]) for n in live if deps[n]},
        "blocked": blocked, "conflicts": conflicts, "active": sorted(active),
        "accepted": accepted, "cancelled": sorted(cancelled), "worktrees_checked": inspect_git,
        "evidence_verified": False,
        "limits": "Static candidates only. Recheck evidence, ownership and resource availability before each batch.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", help="Parallel, architecture or Git plan JSON; - reads stdin")
    parser.add_argument("--facts", help="External observations JSON instead of inline facts")
    parser.add_argument("--check-worktrees", action="store_true", help="Also check local branch occupancy")
    parser.add_argument("--strict", action="store_true", help="Exit 1 for unresolved blockers")
    args = parser.parse_args()
    try:
        data = mapping(load(args.plan), "plan")
        if args.facts and "facts" in data:
            raise ValueError("Use inline facts or --facts, not both")
        facts = load(args.facts) if args.facts else data.get("facts", {})
        report = check(data, facts, project_root(), args.check_worktrees)
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return int(args.strict and bool(report["blocked"]))
    except (ValueError, OSError, subprocess.TimeoutExpired, RecursionError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
