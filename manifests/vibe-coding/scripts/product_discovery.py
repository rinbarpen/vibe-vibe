#!/usr/bin/env python3
"""Analyze an explicitly provided, aggregate task funnel; collects no events."""
from __future__ import annotations

import argparse
from fractions import Fraction
import json
from pathlib import Path


def _object(value, required, where, optional=()):
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected an object")
    if set(required) - value.keys() or value.keys() - set(required) - set(optional):
        raise ValueError(f"{where}: expected {', '.join(required)}; optional {', '.join(optional) or 'none'}")


def _string(value, where):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: expected a non-empty string")
    return value


def _integer(value, minimum, maximum, where):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{where}: expected integer between {minimum} and {maximum}")
    return value


def _batch(value, size, where, minimum):
    _object(value, ("kind", "source", "window", "counts"), where)
    if value["kind"] not in ("observed", "simulated"):
        raise ValueError(f"{where}.kind: expected observed or simulated")
    source = _string(value["source"], f"{where}.source")
    window = _string(value["window"], f"{where}.window")
    counts = value["counts"]
    if not isinstance(counts, list) or len(counts) != size:
        raise ValueError(f"{where}.counts: expected one count for each step")
    for count in counts:
        _integer(count, 0, 10**15, f"{where}.counts")
    if any(a < b for a, b in zip(counts, counts[1:])):
        raise ValueError(f"{where}.counts: funnel counts must be non-increasing")
    report = {"kind": value["kind"], "source": source, "window": window}
    rate = None
    if counts[0] >= minimum:
        rate = Fraction(counts[-1], counts[0])
        report.update(counts=counts, losses=[a - b for a, b in zip(counts, counts[1:])],
                      success_percent=float(rate * 100))
    else:
        report["suppressed"] = "start count below min_starts"
    return report, rate


def analyze(data):
    _object(data, ("schema_version", "task", "unit", "steps", "groups"), "input")
    _integer(data["schema_version"], 1, 1, "schema_version")
    task = _string(data["task"], "task")
    unit = _string(data["unit"], "unit")
    steps = data["steps"]
    if not isinstance(steps, list) or len(steps) < 2:
        raise ValueError("steps: expected at least two ordered steps")
    if len({_string(step, "step") for step in steps}) != len(steps):
        raise ValueError("steps: expected distinct step names")
    groups = data["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups: expected at least one group")
    reports, identifiers = [], set()
    for index, group in enumerate(groups):
        where = f"groups[{index}]"
        _object(group, ("id", "min_starts", "target_bps", "max_drop_bps", "baseline", "candidate"),
                where, ("baseline_reason",))
        group_id = _string(group["id"], f"{where}.id")
        if group_id in identifiers:
            raise ValueError(f"{where}.id: duplicate group")
        identifiers.add(group_id)
        minimum = _integer(group["min_starts"], 1, 10**15, f"{where}.min_starts")
        target = _integer(group["target_bps"], 0, 10_000, f"{where}.target_bps")
        max_drop = _integer(group["max_drop_bps"], 0, 10_000, f"{where}.max_drop_bps")
        candidate, candidate_rate = _batch(group["candidate"], len(steps), f"{where}.candidate", minimum)
        baseline, baseline_rate = None, None
        report = {"id": group_id, "min_starts": minimum, "target_bps": target,
                  "max_drop_bps": max_drop, "candidate": candidate, "target": "NOT_RUN",
                  "non_regression": "NOT_RUN", "evidence": "INSUFFICIENT"}
        if group["baseline"] is None:
            report["baseline_reason"] = _string(group.get("baseline_reason"), f"{where}.baseline_reason")
            report["non_regression"] = "N/A"
        else:
            if "baseline_reason" in group:
                raise ValueError(f"{where}.baseline_reason: only for a missing baseline")
            baseline, baseline_rate = _batch(group["baseline"], len(steps), f"{where}.baseline", minimum)
        report["baseline"] = baseline
        if candidate_rate is not None:
            report["target"] = "PASS" if candidate_rate * 10_000 >= target else "FAIL"
            if baseline_rate is not None:
                delta = candidate_rate - baseline_rate
                report["delta_percentage_points"] = float(delta * 100)
                report["non_regression"] = "PASS" if delta * 10_000 >= -max_drop else "FAIL"
            if baseline_rate is not None or baseline is None:
                report["evidence"] = ("OBSERVED_DECLARED" if all(
                    batch["kind"] == "observed" for batch in (candidate, baseline) if batch is not None
                ) else "SIMULATED")
        report["accepted"] = (report["evidence"] == "OBSERVED_DECLARED" and report["target"] == "PASS"
                              and report["non_regression"] in ("PASS", "N/A"))
        reports.append(report)
    return {"task": task, "unit": unit, "steps": steps, "groups": reports,
            "accepted": all(report["accepted"] for report in reports)}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON property")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--require-pass", action="store_true")
    args = parser.parse_args()
    try:
        result = analyze(json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=_unique_object))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Invalid funnel input: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(args.require_pass and not result["accepted"])


if __name__ == "__main__":
    raise SystemExit(main())
