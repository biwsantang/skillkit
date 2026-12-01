"""Run Skillkit's own bundled authoring utilities without installing its plugin."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SCRIPTS = {
    "scaffold": ("create", "plugin_skills_scaffold.py"),
    "coverage": ("evaluate", "coverage_report.py"),
    "review": ("evaluate", "render_review.py"),
    "compare": ("evaluate", "compare_reports.py"),
}


def script_path(name: str) -> Path:
    group, filename = SCRIPTS[name]
    bundled = Path(__file__).resolve().parent / "_authoring" / group / filename
    if bundled.is_file():
        return bundled
    skill = "create-skill" if group == "create" else "evaluate-skill"
    source = (
        Path(__file__).resolve().parents[2]
        / "plugins/skillkit/skills"
        / skill
        / "scripts"
        / filename
    )
    if source.is_file():
        return source
    raise ValueError(f"Skillkit authoring utility is unavailable: {name}")


def main(argv: list[str], root: Path) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=tuple(SCRIPTS))
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        path = script_path(args.tool)
    except ValueError as exc:
        parser.error(str(exc))
    try:
        return subprocess.run(
            [sys.executable, str(path), *args.arguments], cwd=root, check=False
        ).returncode
    except OSError as exc:
        print(f"authoring utility could not start: {exc}", file=sys.stderr)
        return 2
