#!/usr/bin/env python3
"""Read-only checks on measured lesson samples, not a proof of an entire lesson."""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import sys


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("expected a finite number")
    return value


def vector(values, dimensions=(2, 3)):
    if not isinstance(values, list) or len(values) not in dimensions:
        raise ValueError(f"expected an array of length in {dimensions}")
    return [number(v) for v in values]


def motion(expected_m, px_per_m, observed_px):
    """All tracked objects should undergo the same signed horizontal displacement."""
    if number(px_per_m) <= 0:
        raise ValueError("px_per_m must be positive")
    expected = number(expected_m) * px_per_m
    if not isinstance(observed_px, list) or len(observed_px) < 2:
        raise ValueError("track at least two objects")
    values = [number(x) for x in observed_px]
    spread = max(values) - min(values)
    error = max(spread, max(abs(x - expected) for x in values))
    return error, f"expected={expected:g}px observed={values}px spread={spread:g}px"


def midpoint(a, b, point):
    a = vector(a)
    b = vector(b, (len(a),))
    if a == b:
        raise ValueError("segment endpoints coincide")
    expected = [x / 2 + y / 2 for x, y in zip(a, b)]
    return math.dist(expected, vector(point, (len(a),))), f"midpoint={expected}"


def directions(u, v, parallel):
    u = vector(u)
    v = vector(v, (len(u),))
    a, b = math.hypot(*u), math.hypot(*v)
    if not a or not b or not math.isfinite(max(a, b)):
        raise ValueError("direction vectors must have finite nonzero length")
    x, y = [i / a for i in u], [j / b for j in v]
    if parallel:
        return min(math.dist(x, y), math.dist(x, [-i for i in y])), "unit direction gap"
    return abs(math.fsum(i * j for i, j in zip(x, y))), "absolute normalized dot product"


def quadratic(abc, vertex, roots):
    """Full real graph of ax²+bx+c; one distinct marker for a double root."""
    a, b, c = (Fraction(str(x)) for x in vector(abc, (3,)))
    if not a:
        raise ValueError("quadratic coefficient is zero")
    disc = b*b - 4*a*c
    apex = [float(-b/(2*a)), float(-disc/(4*a))]
    observed = sorted(vector(roots, (0, 1, 2)))
    expected = []
    if disc == 0:
        expected = [apex[0]]
    elif disc > 0:
        # Compute the smaller root via the product to avoid cancellation.
        q = -(float(b) + math.copysign(math.sqrt(disc), float(b))) / 2
        if not q or not math.isfinite(q):
            raise ValueError("rescale the coefficients before checking")
        expected = sorted([q / float(a), float(c) / q])
    detail = f"vertex={apex} roots={expected} observed_roots={observed}"
    error = math.dist(apex, vector(vertex, (2,)))
    if len(expected) != len(observed) or len(observed) != len(set(observed)):
        return None, detail + " (distinct root count mismatch)"
    return max([error] + [abs(x-y) for x, y in zip(expected, observed)]), detail


def event(expected, paths):
    """Compare normalized observations to independent predictions, not to one another."""
    required = {"play", "drag", "keyboard", "button"}
    if not isinstance(paths, dict) or not required.issubset(paths):
        raise ValueError("event requires play, drag, keyboard and button observations")
    if not isinstance(expected, dict) or not expected:
        raise ValueError("expected a nonempty event state")
    for state in [expected, *paths.values()]:
        if not isinstance(state, dict) or state.keys() != expected.keys():
            raise ValueError("incomplete or inconsistent event fields")
        if any(not isinstance(x, str) or not x.strip() for x in (*state.keys(), *state.values())):
            raise ValueError("use nonempty normalized strings for event fields")
    mismatches = [f"{route}.{field}" for route, state in paths.items()
                  for field, value in expected.items() if state[field] != value]
    return len(mismatches), "mismatches: " + (", ".join(mismatches) or "none")


CHECKS = {"event": event, "motion": motion, "midpoint": midpoint, "quadratic": quadratic,
          "parallel": lambda u, v: directions(u, v, True),
          "perpendicular": lambda u, v: directions(u, v, False)}


def check(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array of observations")
    seen = set()
    failed = False
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"row {index}: expected an object")
        args = row.copy()
        name, kind = args.pop("case"), args.pop("kind")
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError(f"row {index}: case must be nonempty and unique")
        seen.add(name)
        tol = number(args.pop("tolerance"))
        if tol < 0 or kind not in CHECKS or (kind == "event" and tol != 0):
            raise ValueError(f"row {index}: invalid tolerance or unsupported kind")
        error, detail = CHECKS[kind](**args)
        if error is not None and not math.isfinite(error):
            raise ValueError(f"row {index}: nonfinite error")
        ok = error is not None and error <= tol
        failed |= not ok
        delta = 'n/a' if error is None else f'{error:.8g}'
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}; error={delta} tolerance={tol:g}")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("samples", type=Path, help="UTF-8 JSON measurements; see references/subject-accuracy.md")
    args = parser.parse_args()
    try:
        return check(json.loads(args.samples.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
