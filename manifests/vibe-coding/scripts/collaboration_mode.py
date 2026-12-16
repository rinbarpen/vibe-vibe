"""The project mode is selected once, independently of tasks and delivery modes."""
from __future__ import annotations

import argparse
from pathlib import Path

MODES = ("solo", "team", "cross-team")
MODE_FILE = "VIBE_COLLABORATION"


def project_root() -> Path:
    # Portable scripts also appear in rules/vibe-coding/scripts/.
    root = Path(__file__).resolve().parents[1]
    if root.parts[-2:] == ("rules", "vibe-coding"):
        return root.parent.parent
    return root


def read_mode(root: Path) -> str | None:
    path = root / MODE_FILE
    if path.is_symlink():
        raise ValueError(f"{path} must not be a symlink")
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError(f"{path} must be a regular file")
    mode = path.read_text(encoding="utf-8").strip()
    if mode not in MODES:
        raise ValueError(f"Invalid {path}: expected one of {', '.join(MODES)}")
    return mode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--collaboration", choices=MODES, action="append")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    requested = set(args.collaboration or [])
    if len(requested) > 1:
        parser.error("conflicting --collaboration values")
    try:
        existing = read_mode(args.root)
        if existing and requested and existing not in requested:
            parser.error(f"{MODE_FILE} is already {existing}; reinstallation cannot switch modes")
        mode = existing or next(iter(requested), "solo")
        if not args.dry_run and (args.stage or not existing):
            dest = args.stage or args.root
            dest.mkdir(parents=True, exist_ok=True)
            with (dest / MODE_FILE).open("x", encoding="utf-8", newline="\n") as f:
                f.write(mode + "\n")
        print(f"Collaboration: {mode} ({MODE_FILE})")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
