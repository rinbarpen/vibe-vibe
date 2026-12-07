#!/usr/bin/env python3
"""Publish the selected Vibe Coding guides for both installation layouts."""

import argparse
import os
from pathlib import Path
import re
import tempfile


def render(source: Path, target: Path, names: str, *, force=False, dry_run=False):
    selected = list(dict.fromkeys(names.split(","))) if names else []
    files = {}
    for name in selected:
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name):
            raise ValueError(f"Invalid scenario name: {name!r}")
        guide = source / "scenarios" / name / "CLAUDE.md"
        if not guide.is_file():
            raise ValueError(f"No guide for scenario: {name}")
        files[f"{name}.md"] = guide.read_bytes()

    lines = [
        "# Selected Vibe Coding scenarios",
        "",
        "Read the guides alongside the project instructions and applicable rules. "
        "Examples describe project choices, not installed runtimes or successful tests. "
        "Only the guides listed below belong to this selection.",
        "",
    ]
    lines += [f"- [{name}]({name}.md)" for name in selected] or ["No scenario selected."]
    files["INDEX.md"] = ("\n".join(lines) + "\n").encode("utf-8")

    directory = target / "references/scenarios"
    for path in (directory.parent, directory, *(directory / name for name in files)):
        expected = path.is_dir if path in (directory.parent, directory) else path.is_file
        if path.is_symlink() or (path.exists() and not expected()):
            raise ValueError(f"Invalid scenario guide output path: {path}")
    for name, content in files.items():
        dest = directory / name
        label = dest.relative_to(target).as_posix()
        if dest.exists() and not force:
            print(f"  SKIP  {label} (exists)")
        elif dry_run:
            print(f"  WILL  {label}")
        else:
            directory.mkdir(parents=True, exist_ok=True)
            fd, temporary = tempfile.mkstemp(prefix=".scenario-", dir=directory)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(content)
                if dest.exists():
                    os.chmod(temporary, dest.stat().st_mode & 0o777)
                else:
                    os.chmod(temporary, 0o644)
                os.replace(temporary, dest)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
            print(f"  COPY  {label}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--scenarios", default="")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        render(Path(__file__).resolve().parents[1], args.target, args.scenarios,
               force=args.force, dry_run=args.dry_run)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Scenario guides: {exc}\n")


if __name__ == "__main__":
    main()
