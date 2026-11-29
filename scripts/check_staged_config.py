"""Check staged JSON, TOML, and YAML syntax without modifying the index."""

import json
import subprocess
import sys
from pathlib import PurePosixPath

import yaml

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib


def main() -> int:
    paths = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
        check=True,
        capture_output=True,
    ).stdout.split(b"\0")
    failures = []
    for raw in filter(None, paths):
        path = raw.decode("utf-8", errors="surrogateescape")
        parts = PurePosixPath(path)
        if "fixtures" in parts.parts or parts.suffix not in {".json", ".toml", ".yml", ".yaml"}:
            continue
        data = subprocess.run(["git", "show", f":{path}"], check=True, capture_output=True).stdout
        try:
            text = data.decode("utf-8")
            if parts.suffix == ".json":
                json.loads(text)
            elif parts.suffix == ".toml":
                tomllib.loads(text)
            else:
                list(yaml.safe_load_all(text))
        except (UnicodeError, ValueError, yaml.YAMLError) as exc:
            failures.append(f"{path}: {exc}")
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
