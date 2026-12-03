#!/usr/bin/env python3
"""Check and search an Auto-Research evidence ledger beside the upstream ARIS wiki."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


IDENTIFIER = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PROOF_STATES = {"not-applicable", "open", "proof-checked", "counterexample"}
EXPERIMENT_RELATIONS = {"supports", "contradicts", "inconclusive", "not-tested"}


def inside(root, name):
    if (
        not isinstance(name, str)
        or any(part in {"", ".", ".."} for part in name.split("/"))
        or any(c in name for c in '\\:*?"<>|')
        or any(ord(c) < 32 for c in name)
    ):
        raise ValueError(f"expected project-relative source file: {name!r}")
    path = root
    for part in name.split("/"):
        path = path / part
        if path.is_symlink():
            raise ValueError(f"symlink is not a stable source: {name}")
    if not path.is_file():
        raise ValueError(f"missing source file: {name}")
    return path


def text(row, key):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be nonempty text")
    return value


def evidence(root, row):
    if not isinstance(row, dict):
        raise ValueError("evidence item must be an object")
    name = text(row, "path")
    path = inside(root, name)
    raw = path.read_bytes()
    digest = text(row, "sha256")
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"source SHA-256 mismatch: {name}")
    anchors = row.get("lines")
    if (
        not isinstance(anchors, list)
        or len(anchors) != 2
        or any(type(line) is not int for line in anchors)
        or not 1 <= anchors[0] <= anchors[1] <= len(raw.decode("utf-8").splitlines())
    ):
        raise ValueError(f"invalid source line range: {name}")
    kind = text(row, "kind")
    relation = text(row, "relation")
    if kind == "proof":
        if relation not in {"proof", "counterexample"}:
            raise ValueError("proof relation must be proof or counterexample")
    elif kind != "experiment" or relation not in EXPERIMENT_RELATIONS:
        raise ValueError("invalid experimental evidence kind or relation")
    note = text(row, "note")
    return {"kind": kind, "relation": relation, "path": name, "lines": anchors, "sha256": digest, "note": note}


def read_ledger(root, name):
    contract = json.loads(inside(root, name).read_text(encoding="utf-8"))
    ledger = contract.get("wiki_index") if isinstance(contract, dict) else None
    if (
        not isinstance(ledger, dict)
        or type(ledger.get("schema_version")) is not int
        or ledger["schema_version"] != 1
        or not isinstance(ledger.get("claims"), list)
    ):
        raise ValueError("expected wiki_index with schema_version 1 and a claims list")
    claims, errors = {}, []
    seen = set()
    for index, row in enumerate(ledger["claims"], 1):
        label = f"claim #{index}"
        try:
            if not isinstance(row, dict):
                raise ValueError("expected claim object")
            claim_id = text(row, "id")
            label = claim_id
            if IDENTIFIER.fullmatch(claim_id) is None or claim_id in seen:
                raise ValueError("invalid or duplicate claim id")
            seen.add(claim_id)
            claim, scope, proof_status = (text(row, key) for key in ("claim", "scope", "proof_status"))
            if proof_status not in PROOF_STATES:
                raise ValueError("invalid proof_status")
            if not isinstance(row.get("evidence"), list):
                raise ValueError("evidence must be a list, empty when untested")
            refs = [evidence(root, item) for item in row["evidence"]]
            proof_relations = {item["relation"] for item in refs if item["kind"] == "proof"}
            required = {"proof-checked": "proof", "counterexample": "counterexample"}
            if proof_status in required and required[proof_status] not in proof_relations:
                raise ValueError(f"{proof_status} requires a separate {required[proof_status]} source")
            if proof_status == "not-applicable" and proof_relations:
                raise ValueError("not-applicable cannot include proof evidence")
            if proof_status != "open" and proof_relations == {"proof", "counterexample"}:
                raise ValueError("conflicting proof evidence requires open status until reviewed")
            experiment_relations = {item["relation"] for item in refs if item["kind"] == "experiment"}
            claims[claim_id] = {
                "id": claim_id, "claim": claim, "scope": scope, "proof_status": proof_status,
                "experiment_relations": sorted(experiment_relations or {"not-tested"}),
                "citations": refs,
            }
        except (ValueError, OSError) as exc:
            errors.append(f"{label}: {exc}")
    return claims, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--ledger", default="refine-logs/contracts/CLAIM_EVIDENCE.json")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="Verify evidence references without writing.")
    query = actions.add_parser("query", help="Search claims, scope, or evidence notes.")
    query.add_argument("terms", nargs="*")
    query.add_argument("--relation", choices=sorted(EXPERIMENT_RELATIONS))
    args = parser.parse_args()
    try:
        claims, errors = read_ledger(args.root.resolve(strict=True), args.ledger)
    except (ValueError, OSError) as exc:
        print(f"invalid ledger: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if args.action == "check":
        noun = "claim" if len(claims) == 1 else "claims"
        print(f"Research Wiki evidence: {len(claims)} {noun}, verified references")
        return 0
    hits = []
    for claim in sorted(claims.values(), key=lambda row: row["id"]):
        haystack = " ".join([claim["id"], claim["claim"], claim["scope"]]
                            + [item["note"] for item in claim["citations"]]).casefold()
        if args.relation and args.relation not in claim["experiment_relations"]:
            continue
        if all(term.casefold() in haystack for term in args.terms):
            hits.append(claim)
    print(json.dumps({"claims": hits}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
