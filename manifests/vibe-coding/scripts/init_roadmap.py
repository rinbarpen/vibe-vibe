"""Seed an opt-in project roadmap without overwriting existing entries."""

import argparse
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Existing project directory (default: current directory)")
    args = parser.parse_args()
    destination = args.root / "ROADMAP.md"
    template = Path(__file__).resolve().parents[1] / "templates" / "ROADMAP.md.example"
    try:
        content = template.read_bytes()
        with destination.open("xb") as output:
            output.write(content)
    except FileExistsError:
        print(f"Already exists; left unchanged: {destination}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Roadmap initialization failed: {exc}", file=sys.stderr)
        return 2
    print(f"Created {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
