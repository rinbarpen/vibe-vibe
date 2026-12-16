"""Strict JSON input and deterministic identities shared by collaboration checks."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from architecture_delivery import invalid_constant, nonblank, unique_object


def load(filename):
    text = sys.stdin.read() if filename == "-" else Path(filename).read_text(encoding="utf-8")
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def mapping(value, at, allowed=None):
    if not isinstance(value, dict):
        raise ValueError(f"{at}: expected object")
    for key in value:
        nonblank(key, at)
        if allowed is not None and key not in allowed:
            raise ValueError(f"{at}: unknown key {key}")
    return value


def labels(value, at):
    return {key: nonblank(text, f"{at}.{key}") for key, text in mapping(value, at).items()}


def version(data):
    if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise ValueError("schema_version: expected integer 1")


def digest(value):
    encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(encoded.encode("utf-8")).hexdigest()


def commit(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", value):
        raise ValueError("Expected a full commit SHA")
    return value
