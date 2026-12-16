#!/usr/bin/env python3
"""Preview one work package's responsibility route. No state or authorization."""
import argparse
import json
import sys

sys.dont_write_bytecode = True
from collaboration_mode import MODES, project_root, read_mode

ROLES = {
    "business": "product-owner",
    "architecture": "technical-owner",
    "module": "module-owner",
    "contract": "contract-owner",
    "integration": "integration-owner",
    "review": "reviewer",
    "acceptance": "acceptor",
    "release": "release-owner",
}


def nonempty(value):
    if not value.strip():
        raise argparse.ArgumentTypeError("expected a non-empty identifier")
    return value.strip()


def route(args):
    mode = args.installed or "solo"
    result = {"mode": mode, "source": "project" if args.installed else "default"}
    # Existing evidence requirements also apply in solo projects.
    seen = {party for party, revision in args.seen if revision == args.revision}
    missing = sorted(set(args.require) - seen)
    if args.require:
        result.update(revision=args.revision, missing=missing)

    if args.event == "cancel":
        return dict(result, next="check-recovery")
    if args.event == "failure":
        return dict(result, next="return-to-executor", recheck="integration")
    if args.decision:
        result["role"] = ROLES[args.decision]
        owners = sorted(set(args.owner))
        if not owners and mode == "solo":
            return dict(result, next="existing-workflow")
        if len(owners) != 1:
            return dict(result, next="clarify-owner", candidates=owners)
        return dict(result, next="ask-owner", owner=owners[0])
    if missing:
        return dict(result, next="wait-for-evidence")
    if args.require:
        return dict(result, next="verify-evidence")
    return dict(result, next={"solo": "existing-workflow", "team": "check-responsibilities",
                              "cross-team": "check-shared-contract"}[mode])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for level in ("project", "task"):
        parser.add_argument("--" + level + "-mode", choices=MODES, type=str.lower, action="append",
                            help="Assert the initialized mode; does not override it")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--decision", choices=ROLES, help="A new decision is needed")
    action.add_argument("--event", choices=("cancel", "failure"), help="Cancellation or failed integration")
    parser.add_argument("--owner", action="append", type=nonempty, default=[],
                        help="Candidate decision maker (repeat for conflicting sources)")
    parser.add_argument("--revision", type=nonempty, help="Current contract or change revision")
    parser.add_argument("--require", action="append", type=nonempty, default=[], metavar="PARTY")
    parser.add_argument("--seen", action="append", nargs=2, type=nonempty, default=[],
                        metavar=("PARTY", "REVISION"), help="Evidence reference observed, not approval")
    args = parser.parse_args()
    try:
        args.installed = read_mode(project_root())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for key in ("project_mode", "task_mode"):
        modes = set(getattr(args, key) or ())
        if len(modes) > 1:
            parser.error(f"conflicting {key} declarations")
        if modes and (args.installed or "solo") not in modes:
            parser.error("mode conflicts with project initialization; overrides are disabled")
    if args.owner and not args.decision:
        parser.error("--owner requires --decision")
    if bool(args.revision) != bool(args.require) or (args.seen and not args.require):
        parser.error("evidence comparison requires --revision and at least one --require")
    print(json.dumps(route(args), ensure_ascii=False))


if __name__ == "__main__":
    main()
