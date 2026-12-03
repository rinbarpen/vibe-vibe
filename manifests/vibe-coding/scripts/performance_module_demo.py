#!/usr/bin/env python3
"""Run repeatable synthetic workload measurements, yielding an example record."""
from __future__ import annotations

import argparse
import cProfile
import io
import json
import platform
import pstats
from time import perf_counter_ns


def linear(rows, queries):
    return [tuple(value for row_key, value in rows if row_key == key) for key in queries]


def indexed(rows, queries):
    index = {}
    for key, value in rows:
        index.setdefault(key, []).append(value)
    frozen = {key: tuple(values) for key, values in index.items()}
    return [frozen.get(key, ()) for key in queries]


def measurement(implementation, rows, queries):
    start = perf_counter_ns()
    output = implementation(rows, queries)
    return (perf_counter_ns() - start) / 1_000_000, output


def bounded(minimum, maximum):
    def parse(value):
        integer = int(value)
        if not minimum <= integer <= maximum:
            raise argparse.ArgumentTypeError(f"expected integer in [{minimum}, {maximum}]")
        return integer
    return parse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=bounded(1, 8192), default=4096)
    parser.add_argument("--queries", type=bounded(1, 1024), default=512)
    parser.add_argument("--runs", type=bounded(3, 12), default=5)
    args = parser.parse_args()

    rows = tuple(((number * 17) % 131, number) for number in range(args.rows))
    queries = tuple((number * 19) % 149 for number in range(args.queries))
    variants = {"baseline": linear, "candidate": indexed}
    expected = [[value for key, value in rows if key == x] for x in queries]
    expected = [tuple(values) for values in expected]
    for implementation in variants.values():
        # Warm each variant once; additionally verify empty and repeated-key behavior.
        assert implementation(rows, queries) == expected
        assert implementation((), (0, 0, 1)) == [(), (), ()]
        assert implementation(((0, 1), (0, 5)), (0, 0, 1)) == [(1, 5), (1, 5), ()]

    samples = {variant: [] for variant in variants}
    for run in range(args.runs):
        # Alternating order counters simple drift. Every timed indexed run rebuilds the index.
        order = list(variants) if run % 2 == 0 else list(reversed(variants))
        for variant in order:
            elapsed, output = measurement(variants[variant], rows, queries)
            if output != expected:
                raise RuntimeError(f"{variant}: timed output differs from fixture reference")
            samples[variant].append(elapsed)

    profile = cProfile.Profile()
    profile.runcall(linear, rows, queries)
    stream = io.StringIO()
    pstats.Stats(profile, stream=stream).strip_dirs().sort_stats("tottime").print_stats(5)
    command = f"python3 scripts/performance_module_demo.py --rows {args.rows} --queries {args.queries} --runs {args.runs}"
    report = {
        "schema_version": 1, "example": True, "module": "demo-keyed-batch-lookup",
        "environment": f"{platform.platform()} / {platform.python_implementation()} {platform.python_version()}",
        "workload": (f"{args.rows} synthetic rows, {args.queries} queries, one warm-up, "
                     "alternating run order, single process, index build included"),
        "profile": stream.getvalue().strip(),
        "metrics": [{"id": "batch-duration", "unit": "ms", "direction": "lower",
                     "budget": 5000, "max_regression_pct": 10}],
    }
    for variant, implementation in variants.items():
        report[variant] = {
            "revision": f"demo-{implementation.__name__}-v1",
            "command": command,
            "correctness": {
                "passed": True,
                "evidence": "Output checked for every timed run against the fixture, plus empty/duplicate cases.",
            },
            "measurements": {"batch-duration": samples[variant]},
        }
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
