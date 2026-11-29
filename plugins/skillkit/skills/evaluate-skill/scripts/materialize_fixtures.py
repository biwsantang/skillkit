#!/usr/bin/env python3
"""Copy a skill's evaluation directory to a scratch directory, restoring
fixture files stored with a `.fixture` suffix (for example SKILL.md.fixture) to
their real names. Fixtures are stored suffixed so repository validators do not
treat synthetic skills as published ones. Run the suite from the copy."""

import argparse
import shutil
import sys
from pathlib import Path


def materialize(source: Path, destination: Path) -> int:
    if not source.is_dir():
        raise SystemExit(f"source is not a directory: {source}")
    if destination.exists():
        raise SystemExit(f"destination already exists: {destination}")
    shutil.copytree(source, destination, symlinks=False)
    count = 0
    for path in sorted(destination.rglob("*.fixture")):
        if path.is_file() and not path.is_symlink():
            path.rename(path.with_suffix(""))
            count += 1
    return count


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="a skill's evaluation directory")
    parser.add_argument("destination", type=Path, help="new scratch directory (must not exist)")
    args = parser.parse_args(argv)
    print(
        f"restored {materialize(args.source, args.destination)} fixture file(s) into {args.destination}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
