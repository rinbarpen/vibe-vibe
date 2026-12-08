#!/usr/bin/env python3
"""Generate a threshold report from measured JSON; does not run the evaluation."""

import argparse
from datetime import datetime
import json
import math
from pathlib import Path


# (direction, target, alert boundary). Equality at the target passes; only
# crossing the alert boundary raises ALERT. Values in between are WARN.
THRESHOLDS = {
    "task_success_rate": ("min", 85.0, 70.0),
    "tool_call_success_rate": ("min", 90.0, 80.0),
    "avg_latency_sec": ("max", 5.0, 10.0),
    "avg_tokens_per_run": ("max", 10_000, 50_000),
    "avg_cost_per_run": ("max", 0.05, 0.20),
}


def metric_status(metric, value, direction, target, alert):
    if value is None:
        return "NOT RUN"
    if (
        type(value) not in (int, float)
        or (isinstance(value, float) and not math.isfinite(value))
        or value < 0
        or (direction == "min" and value > 100)
    ):
        raise ValueError(f"Invalid numeric value for {metric}")
    if direction == "min":
        return "PASS" if value >= target else "ALERT" if value < alert else "WARN"
    return "PASS" if value <= target else "ALERT" if value > alert else "WARN"


def render_report(results):
    if not isinstance(results, dict):
        raise ValueError("Eval input must be a JSON object")
    lines = [
        f"# Agent Eval Report — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        "## Summary",
        "",
        "| Metric | Value | Target | Status |",
        "|--------|-------|--------|--------|",
    ]
    not_pass = []
    for metric, (direction, target, alert) in THRESHOLDS.items():
        value = results.get(metric)
        status = metric_status(metric, value, direction, target, alert)
        if status != "PASS":
            not_pass.append(f"{metric} ({status})")
        op = ">=" if direction == "min" else "<="
        display = value if value is not None else "N/A"
        lines.append(f"| {metric} | {display} | {op} {target:g} | {status} |")
    verdict = "NOT PASS — " + ", ".join(not_pass) if not_pass else "ALL METRICS PASS"
    lines += ["", f"**Result: {verdict}**", "", "## Per-Case Results", ""]
    cases = results.get("cases", [])
    if not isinstance(cases, list):
        raise ValueError("cases must be a list")
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each case must be an object")
        passed = case.get("passed")
        if passed is not None and type(passed) is not bool:
            raise ValueError("Case passed must be a boolean when present")
        status = "NOT RUN" if passed is None else ("PASS" if passed else "FAIL")
        lines.append(f"- [{status}] {case.get('name', 'unknown')}")
    return "\n".join(lines) + "\n", not not_pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=Path("data/eval/results.json"))
    parser.add_argument("output", nargs="?", type=Path, default=Path("docs/eval/report.md"))
    args = parser.parse_args(argv)
    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("Report output must not overwrite the input")
        results = json.loads(args.input.read_text(encoding="utf-8"))
        report, passed = render_report(results)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Eval report: {exc}\n")
    print(report, end="")
    print(f"\nReport saved to: {args.output}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
