#!/usr/bin/env python3
"""Read-only checks for subsystem planning and performance/review evidence."""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

ID = re.compile(r"[a-z][a-z0-9_-]*\Z")
WINDOWS_RESERVED = re.compile(r"(?i)(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?\Z")
COMMON_CASES = {"trust-boundaries", "secrets-and-audit", "failure-and-recovery"}
SECURITY_CASES = {
    "payment": {"amount-and-order", "idempotency", "provider-events", "refund-and-reconciliation"},
    "auth": {"identity-and-permissions", "session-and-revocation", "credential-and-rate-controls",
             "mfa-and-account-recovery"},
}


def obj(value, keys, at):
    if not isinstance(value, dict):
        raise ValueError(f"{at}: expected object")
    missing, extra = set(keys) - value.keys(), value.keys() - set(keys)
    if missing or extra:
        raise ValueError(f"{at}: missing {sorted(missing)}, unknown {sorted(extra)}")
    return value


def nonblank(value, at):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{at}: expected non-empty trimmed string")
    return value


def identifier(value, at):
    if not ID.fullmatch(nonblank(value, at)):
        raise ValueError(f"{at}: expected an ASCII identifier")
    return value


def seq(value, at, minimum=0):
    if not isinstance(value, list) or len(value) < minimum:
        raise ValueError(f"{at}: expected list with at least {minimum} item(s)")
    return value


def values(value, at, validate=nonblank, minimum=0):
    items = [validate(item, at) for item in seq(value, at, minimum)]
    if len(items) != len(set(items)):
        raise ValueError(f"{at}: duplicate item")
    return items


def choice(value, at, choices):
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{at}: expected one of {sorted(choices)}")
    return value


def path_parts(path, at):
    parts = nonblank(path, at).split("/")
    for part in parts:
        if (part in {"", ".", ".."} or part[-1] in ". "
                or any(c in '\\:*?"<>|' or ord(c) < 32 for c in part)
                or WINDOWS_RESERVED.fullmatch(part)):
            raise ValueError(f"{at}: expected a portable literal relative path: {path}")
    return tuple(part.casefold() for part in parts)


def overlap(a, b):
    n = min(len(a), len(b))
    return a[:n] == b[:n]


def keyed(data, fields, at, minimum=1):
    result = {}
    for row in seq(data, at, minimum):
        item = obj(row, fields, at)
        name = identifier(item["id"], f"{at}.id")
        if name in result:
            raise ValueError(f"{at}: duplicate id {name}")
        result[name] = item
    return result


def package_graph(data):
    obj(data, ("schema_version", "topology", "parallelism", "subsystems", "interfaces", "packages"), "plan")
    topology = choice(data["topology"], "topology", {"modular", "distributed"})
    cap = data["parallelism"]
    if type(cap) is not int or cap < 1:
        raise ValueError("parallelism: expected positive integer")
    modules = keyed(data["subsystems"], ("id", "owner", "responsibility", "node", "owned_data"), "subsystems", 2)
    owners, nodes = {}, set()
    for name, module in modules.items():
        for field in ("owner", "responsibility"):
            nonblank(module[field], f"subsystems.{name}.{field}")
        nodes.add(identifier(module["node"], f"subsystems.{name}.node"))
        for resource in values(module["owned_data"], f"subsystems.{name}.owned_data", identifier):
            if resource in owners:
                raise ValueError(f"owned_data: {resource} has two writers: {owners[resource]}, {name}")
            owners[resource] = name
    if topology == "distributed" and len(nodes) < 2:
        raise ValueError("distributed topology must identify at least two deployment nodes")

    interfaces = keyed(data["interfaces"],
                       ("id", "provider", "consumer", "contract", "compatibility", "failure_handling", "test"),
                       "interfaces")
    associated = set()
    for name, interface in interfaces.items():
        context = f"interfaces.{name}"
        ends = [identifier(interface[field], f"{context}.{field}") for field in ("provider", "consumer")]
        if any(endpoint not in modules for endpoint in ends) or ends[0] == ends[1]:
            raise ValueError(f"{context}: expected two distinct known endpoints")
        associated.update(ends)
        for field in ("contract", "compatibility", "failure_handling", "test"):
            nonblank(interface[field], f"{context}.{field}")
    if missing := set(modules) - associated:
        raise ValueError(f"subsystems with no declared interface: {sorted(missing)}")

    packages = keyed(data["packages"],
                     ("id", "subsystem", "owner", "after", "writes", "locks", "acceptance", "rollback"),
                     "packages")
    needs, writes, locks = {}, {}, {}
    for name, package in packages.items():
        context = f"packages.{name}"
        if identifier(package["subsystem"], f"{context}.subsystem") not in modules:
            raise ValueError(f"{context}: unknown subsystem")
        for field in ("owner", "acceptance", "rollback"):
            nonblank(package[field], f"{context}.{field}")
        needs[name] = set(values(package["after"], f"{context}.after", identifier))
        writes[name] = [path_parts(path, f"{context}.writes") for path in seq(package["writes"], f"{context}.writes")]
        if len(set(writes[name])) != len(writes[name]):
            raise ValueError(f"{context}.writes: duplicate path")
        locks[name] = set(values(package["locks"], f"{context}.locks", identifier))

    return packages, needs, writes, locks


def plan_waves(needs, cap, conflict):
    """Greedy deterministic batches, not evidence of predecessor acceptance."""
    waves, done = [], set()
    while pending := set(needs) - done:
        ready = sorted(name for name in pending if needs[name] <= done)
        if not ready:
            raise ValueError(f"dependency cycle among remaining packages: {sorted(pending)}")
        wave = []
        for name in ready:
            if any(conflict(name, other) for other in wave):
                continue
            wave.append(name)
            if len(wave) == cap:
                break
        waves.append(wave)
        done.update(wave)
    return waves


def plan(data):
    packages, needs, writes, locks = package_graph(data)
    for name in packages:
        if missing := needs[name] - packages.keys():
            raise ValueError(f"packages.{name}: unknown dependencies {sorted(missing)}")

    def conflict(name, other):
        return locks[name] & locks[other] or any(
            overlap(a, b) for a in writes[name] for b in writes[other])

    waves = plan_waves(needs, data["parallelism"], conflict)
    return {
        "status": "planned", "topology": data["topology"], "waves": waves,
        "limits": "Static plan only; verify real paths, shared resources, reviews and predecessor acceptance before dispatch.",
    }, 0


def number(value, at, nonnegative=True):
    try:
        valid = type(value) in (float, int) and math.isfinite(value) and (not nonnegative or value >= 0)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f"{at}: expected finite {'nonnegative ' if nonnegative else ''}number")
    return value


def median(samples):
    ordered = sorted(samples)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    # The difference is bounded for nonnegative samples; their sum might overflow.
    lo, hi = ordered[middle - 1:middle + 1]
    return lo + (hi - lo) / 2


def boolean(value, at):
    if type(value) is not bool:
        raise ValueError(f"{at}: expected boolean")
    return value


def performance(data):
    obj(data, ("schema_version", "example", "module", "environment", "workload", "profile", "metrics",
               "baseline", "candidate"), "performance")
    example = boolean(data["example"], "example")
    for field in ("module", "environment", "workload", "profile"):
        nonblank(data[field], field)
    metrics = keyed(data["metrics"], ("id", "direction", "unit", "budget", "max_regression_pct"), "metrics")
    series = {}
    for variant in ("baseline", "candidate"):
        row = obj(data[variant], ("revision", "command", "correctness", "measurements"), variant)
        nonblank(row["revision"], f"{variant}.revision")
        nonblank(row["command"], f"{variant}.command")
        check = obj(row["correctness"], ("passed", "evidence"), f"{variant}.correctness")
        boolean(check["passed"], f"{variant}.correctness.passed")
        nonblank(check["evidence"], f"{variant}.correctness.evidence")
        measurement = obj(row["measurements"], metrics, f"{variant}.measurements")
        series[variant] = {
            key: [number(sample, f"{variant}.{key}") for sample in seq(samples, f"{variant}.{key}", 3)]
            for key, samples in measurement.items()
        }
    if data["baseline"]["revision"] == data["candidate"]["revision"]:
        raise ValueError("baseline and candidate must identify distinct revisions")
    failures, comparisons = [], {}
    for variant in ("baseline", "candidate"):
        if not data[variant]["correctness"]["passed"]:
            failures.append(f"{variant} correctness")
        if len({len(samples) for samples in series[variant].values()}) != 1:
            raise ValueError(f"{variant}: metrics must share the same run count")
    for key, rule in metrics.items():
        direction = choice(rule["direction"], f"{key}.direction", {"lower", "higher"})
        unit = nonblank(rule["unit"], f"{key}.unit")
        budget = number(rule["budget"], f"{key}.budget")
        allowed = number(rule["max_regression_pct"], f"{key}.max_regression_pct")
        if len(series["baseline"][key]) != len(series["candidate"][key]):
            raise ValueError(f"{key}: baseline and candidate must have equal run counts")
        before, after = (median(series[variant][key]) for variant in ("baseline", "candidate"))
        bounded = after <= budget if direction == "lower" else after >= budget
        # Compute as ratios first and avoid +/- infinity in JSON output.
        delta = after - before if direction == "lower" else before - after
        regression = 0.0 if before == 0 and delta <= 0 else (delta / before) * 100 if before else None
        if regression is not None and not math.isfinite(regression):
            regression = None
        within = delta <= 0 or (regression is not None and regression <= allowed + 1e-9)
        comparisons[key] = {
            "baseline_median": before, "candidate_median": after, "unit": unit,
            "regression_pct": regression, "budget_met": bounded, "regression_limit_met": within,
        }
        if not (bounded and within):
            failures.append(key)
    return {
        "status": "failed" if failures else "example_only" if example else "record_within_limits",
        "example": example, "failed": failures, "comparisons": comparisons,
        "limits": "Compares supplied figures; does not run workloads or verify measurements.",
    }, int(bool(failures))


def sensitive(data, revision):
    obj(data, ("schema_version", "example", "revision", "environment", "author", "reviewer",
               "domains", "checks"), "sensitive")
    example = boolean(data["example"], "example")
    if nonblank(data["revision"], "revision") != revision:
        raise ValueError("revision mismatch: review record is stale for the expected revision")
    nonblank(data["environment"], "environment")
    author, reviewer = (nonblank(data[key], key) for key in ("author", "reviewer"))
    if author.casefold() == reviewer.casefold():
        raise ValueError("reviewer must differ from author")
    domains = values(data["domains"], "domains", minimum=1)
    required = COMMON_CASES.copy()
    for domain in domains:
        choice(domain, "domains", SECURITY_CASES)
        required.update(SECURITY_CASES[domain])
    records = keyed(data["checks"], ("id", "result", "evidence"), "checks", 0)
    blockers = {key: "missing" for key in sorted(required - records.keys())}
    for key, row in records.items():
        status = choice(row["result"], f"{key}.result", {"pass", "fail", "not_run"})
        if status != "not_run" or row["evidence"] != "":
            nonblank(row["evidence"], f"{key}.evidence")
        if status != "pass":
            blockers[key] = status
    return {
        "status": "incomplete" if blockers else "example_only" if example else "record_complete",
        "example": example, "revision": revision, "blockers": blockers,
        "limits": "Review record only; inspect supporting evidence and obtain the project's actual release approval.",
    }, int(bool(blockers))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "performance", "sensitive"):
        command = commands.add_parser(name)
        command.add_argument("record", type=Path)
        if name != "plan":
            command.add_argument("--require-real", action="store_true", help="block synthetic example records")
        if name == "sensitive":
            command.add_argument("--revision", required=True, help="expected current review revision")
    args = parser.parse_args()
    try:
        with args.record.open(encoding="utf-8") as stream:
            data = json.load(stream, object_pairs_hook=unique_object, parse_constant=invalid_constant)
        if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise ValueError("schema_version: expected integer 1")
        if args.command == "sensitive":
            report, status = sensitive(data, args.revision)
        else:
            report, status = {"plan": plan, "performance": performance}[args.command](data)
        if args.command != "plan" and args.require_real and report["example"]:
            report["example_blocked"] = True
            status = 1
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False))
        return status
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
