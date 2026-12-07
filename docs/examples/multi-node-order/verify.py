#!/usr/bin/env python3
"""Forward the original example command to the manifest's canonical verifier."""

from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    run_path(str(root / "manifests/vibe-coding/examples/multi-node-order/verify.py"), run_name="__main__")
