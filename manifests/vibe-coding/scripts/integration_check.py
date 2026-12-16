#!/usr/bin/env python3
"""Reconcile component evidence, combined tests, decisions and an optional local fast-forward."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

sys.dont_write_bytecode = True
from architecture_delivery import choice, nonblank, obj, values
from collaboration_data import digest, labels, load, mapping, version
from collaboration_mode import project_root, read_mode
from integration_git import inspect_landing, land
import parallel_check


def binding(plan):
    """An artifact has its own identity. A check on a set is bound to the entire combination."""
    mapping(plan, "integration", {"schema_version", "id", "integrator", "candidate", "components",
                                  "contracts", "required_checks", "required_approvals", "checks",
                                  "approvals", "blocked", "git", "pull"})
    version(plan)
    for name in ("id", "integrator", "candidate"):
        nonblank(plan.get(name), name)
    components = mapping(plan.get("components"), "components")
    if not components or plan["id"] in components:
        raise ValueError("Declare component tasks distinct from the integration task")
    expected = {}
    for key, row in components.items():
        mapping(row, key, {"version", "owner", "test"})
        nonblank(row.get("owner"), f"{key}.owner")
        expected[key] = {"version": nonblank(row.get("version"), f"{key}.version"), "contracts": {}}
    for name, contract in mapping(plan.get("contracts"), "contracts").items():
        obj(contract, {"version", "provider", "consumers"}, name)
        provider = nonblank(contract["provider"], name)
        consumers = values(contract["consumers"], name, minimum=1)
        if provider in consumers or {provider, *consumers} - components.keys():
            raise ValueError(f"{name}: expected distinct, declared contract parties")
        for task in [provider, *consumers]:
            expected[task]["contracts"][name] = nonblank(contract["version"], name)
    for field in ("checks", "approvals"):
        required = values(plan.get("required_" + field), "required_" + field, minimum=int(field == "checks"))
        mapping(plan.get(field, {}), field, set(required))
    identity = {k: plan[k] for k in ("id", "candidate", "contracts", "git", "pull") if k in plan}
    identity["required_checks"] = sorted(plan["required_checks"])
    identity["required_approvals"] = sorted(plan["required_approvals"])
    identity["versions"] = {key: row["version"] for key, row in components.items()}
    return expected, digest(identity)


def assessment(row, expected, key):
    if row is None:
        return "missing"
    obj(row, {*expected, "result", "evidence"}, key)
    result = choice(row["result"], key, {"pass", "fail", "pending"})
    nonblank(row["evidence"], f"{key}.evidence")
    for field in expected:
        if field == "contracts":
            labels(row[field], f"{key}.contracts")
        else:
            nonblank(row[field], f"{key}.{field}")
    if any(row[name] != value for name, value in expected.items()):
        return "stale"
    return result


def evidence(plan):
    expected, combination = binding(plan)
    issues, passed = [], []

    def hold(kind, key, result, owner, **details):
        issues.append(dict(kind=kind, id=key, result=result, owner=owner, **details))

    for key, spec in expected.items():
        part = plan["components"][key]
        test = part.get("test")
        result = assessment(test, spec, key)
        if result == "pass":
            passed.append(key)
        else:
            found = {k: test[k] for k in spec} if test else None
            hold("component", key, result, part["owner"], expected=spec, observed=found)
    for field in ("checks", "approvals"):
        for key in plan["required_" + field]:
            row = plan.get(field, {}).get(key)
            repair = {}
            if field == "checks" and isinstance(row, dict) and "affected" in row:
                affected = values(row["affected"], "affected", minimum=1)
                if row.get("result") != "fail" or set(affected) - plan["components"].keys():
                    raise ValueError("Only failed checks may identify affected component tasks")
                repair = {task: plan["components"][task]["owner"] for task in affected}
                row = {k: v for k, v in row.items() if k != "affected"}
            result = assessment(row, {"combination": combination}, key)
            if result != "pass":
                extra = {"repair": repair} if result == "fail" and repair else {}
                hold(field, key, result, key if field == "approvals" else plan["integrator"], **extra)
    owners = {k: c["owner"] for k, c in plan["components"].items()}
    owners[plan["id"]] = plan["integrator"]
    for key, reasons in mapping(plan.get("blocked", {}), "blocked", owners.keys()).items():
        for reason in values(reasons, key, minimum=1):
            hold("declared", key, "waiting", owners[key], reason=reason)
    return dict(combination=combination, components_passed=passed, problems=issues,
                evidence_verified=False, release_authorized=False,
                limits="Checks compare supplied references only; verify actual tests, decisions and permissions separately.")


def check_parallel(root, plan, path, problems):
    """Only the scoped upstream facts matter. Never infer acceptance from a scheduled wave."""
    data = mapping(load(path), "parallel plan")
    tasks, needs, *_ = parallel_check.graph(data)
    facts = data.get("facts", {})
    report = parallel_check.check(data, facts, root)
    scope = {plan["id"], *plan["components"]}
    if scope - tasks.keys():
        raise ValueError("Parallel plan does not cover every integration task")
    expected, _ = binding(plan)
    for key in sorted(scope):
        owner = plan["integrator"] if key == plan["id"] else plan["components"][key]["owner"]

        def hold(reason):
            problems.append(dict(kind="parallel", id=key, owner=owner, result="waiting", reason=reason))

        if key in report["cancelled"] or (key in report["active"] and key != plan["id"]):
            hold("cancelled or still active")
        if tasks[key].get("owner", owner) != owner:
            hold("owner changed")
        for reason in report["blocked"].get(key, []):
            hold(reason)
        missing = needs[key] - report["accepted"].keys()
        if missing:
            hold({"await_acceptance": sorted(missing)})
        if key != plan["id"]:
            targets = {**tasks[key].get("requires", {}), **tasks[key].get("changes", {})}
            for name, target in targets.items():
                if expected[key]["contracts"].get(name) != target:
                    hold({"contract": name, "required": target})
            # Scheduling removes accepted tasks, but their version evidence can still
            # disagree with the combination under review. Never let "done" erase that.
            for name, wanted in expected[key]["contracts"].items():
                observed = facts.get("contracts", {}).get(name)
                if observed and observed["version"] != wanted:
                    hold({"contract": name, "required": wanted, "observed": observed["version"]})
    return digest(data)


def pull_check(plan, path, problems):
    if "pull" not in plan:
        if path:
            raise ValueError("Declare the expected pull request in the integration plan first")
        return None
    if "git" not in plan:
        raise ValueError("A pull request needs the local branch and base declaration")
    expected = obj(plan["pull"], {"provider", "api_base", "repo", "number"}, "pull")
    labels(expected, "pull")
    reason, snapshot = "missing PR/MR snapshot", None
    if path:
        data = mapping(load(path), "PR/MR snapshot")
        version(data)
        snapshot = mapping(data.get("pull"), "pull")
        source = mapping(snapshot.get("source"), "pull.source")
        if (data.get("network_performed") is not True or data.get("action") != "pull"
                or dict(source, number=snapshot.get("number")) != expected):
            raise ValueError("Wrong PR/MR snapshot or source")
        if (snapshot.get("head") != plan["candidate"] or snapshot.get("target") != plan["git"]["target"]
                or snapshot.get("branch") != plan["git"]["branch"]):
            reason = "PR/MR head or branch changed"
        elif snapshot.get("merged") is True:
            return snapshot
        elif snapshot.get("base") and snapshot["base"] != plan["git"]["base"]:
            reason = "PR/MR base changed"
        elif snapshot.get("state") in ("open", "opened"):
            return snapshot
        else:
            reason = "PR/MR not open or confirmed merged"
    problems.append(dict(kind="pull", id=plan["id"], owner=plan["integrator"], result="waiting", reason=reason))
    return snapshot


def check(args):
    root = project_root()
    mode = read_mode(root) or "solo"
    plan = load(args.plan)
    report = evidence(plan)
    problems = report["problems"]
    report.update(mode=mode, id=plan["id"], candidate=plan["candidate"], network_performed=False)
    if args.parallel_plan:
        report["parallel_revision"] = check_parallel(root, plan, args.parallel_plan, problems)
    if "git" in plan:
        report["git"] = inspect_landing(root, plan)
        for reason in report["git"]["problems"]:
            problems.append(dict(kind="git", id=plan["id"], owner=plan["integrator"],
                                 result="waiting", reason=reason))
    report["pull"] = pull_check(plan, args.pull, problems)
    failed = any(row["result"] == "fail" for row in problems)
    report["status"] = "failed" if failed else "waiting" if problems else "ready"
    if "git" in plan and not problems:
        report["expect"] = digest([str(root), plan, report])
    if args.apply:
        if not args.expect or args.expect != report.get("expect"):
            raise ValueError("Local merge requires a ready Git preview and its unchanged --expect fingerprint")
        report["landing"] = land(root, plan)
    elif args.expect:
        raise ValueError("--expect requires --apply")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("plan", help="Integration evidence JSON, or - for stdin")
    parser.add_argument("--parallel-plan", help="Also check upstream acceptance against a 2C-1 plan")
    parser.add_argument("--pull", help="Current JSON snapshot from task_sync.py pull --online")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if any conditions are outstanding")
    parser.add_argument("--apply", action="store_true", help="Perform the reviewed local fast-forward")
    parser.add_argument("--expect", help="Exact ready preview fingerprint")
    args = parser.parse_args()
    try:
        report = check(args)
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        if report.get("landing", {}).get("status") == "unconfirmed":
            return 3
        return int(args.strict and report["status"] != "ready")
    except (ValueError, OSError, RecursionError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
