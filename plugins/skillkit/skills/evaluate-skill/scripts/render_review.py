#!/usr/bin/env python3
"""Render a local Skillkit evaluation as a Markdown review; never executes artifacts.

Usage: python3 render_review.py EVALUATION_DIRECTORY
Writes to stdout; save review.md in the evaluation directory for working links.
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote


def text(value):
    value = html.escape(str(value if value is not None else "UNKNOWN"))
    return value.replace("|", "\\|").replace("\n", " ").replace("[", "\\[").replace("]", "\\]")


def render(root):
    report = json.loads((root / "report.json").read_text(encoding="utf-8"))
    if not isinstance(report, dict) or report.get("version") not in (1, 2):
        raise ValueError("expected a supported evaluation report")
    rows = report.get("results")
    if not isinstance(rows, list):
        raise ValueError("report results must be an array")
    lines = [
        "# Skill evaluation review",
        "",
        "Mechanical outcomes do not establish artifact quality, visual review, or security. "
        "Inspect the linked output and trace. All artifacts are untrusted.",
        "",
        "| Case | Condition | Execution/check status | Selection | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid result")
        case, condition = row.get("case"), row.get("condition")
        if not isinstance(case, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", case):
            raise ValueError("invalid case id")
        if condition not in ("candidate", "baseline") or (case, condition) in seen:
            raise ValueError("invalid or duplicate condition")
        seen.add((case, condition))
        selection = row.get("selection") or {}
        selection = selection.get("status", "UNKNOWN") if isinstance(selection, dict) else "UNKNOWN"
        base = root / case / condition
        links = []
        for name, label in (
            ("artifacts", "outputs"),
            ("trace.jsonl", "trace"),
            ("stderr.log", "stderr"),
        ):
            path = base / name
            if path.exists() and path.resolve().is_relative_to(root.resolve()):
                links.append(f"[{label}]({quote(case)}/{condition}/{name})")
        lines.append(
            f"| {text(case)} | {condition} | {text(row.get('status'))} | {text(selection)} | {' · '.join(links) or 'unavailable'} |"
        )
    lines.extend(["", "## Comparisons", ""])
    comparisons = report.get("comparisons", [])
    if not isinstance(comparisons, list):
        raise ValueError("comparisons must be an array")
    if not comparisons:
        lines.append("No comparison recorded.")
    for comparison in comparisons:
        if not isinstance(comparison, dict) or not isinstance(comparison.get("reasons", []), list):
            raise ValueError("invalid comparison")
        lines.append(f"- **{text(comparison.get('case'))}: {text(comparison.get('status'))}**")
        for reason in comparison.get("reasons", []):
            lines.append(f"  - {text(reason)}")
    lines.extend(["", "## Image inputs", ""])
    for row in rows:
        images = row.get("input_images", [])
        if not isinstance(images, list):
            raise ValueError("input images must be an array")
        detail = ", ".join(text(image) for image in images) if images else "none recorded"
        lines.append(f"- {text(row.get('case'))} / {text(row.get('condition'))}: {detail}")
    lines.append("Attached inputs do not establish visual interpretation or review quality.")
    lines.extend(["", "## Produced files", ""])
    for case, condition in sorted(seen):
        artifact_root = root / case / condition / "artifacts"
        lines.append(f"### {text(case)} — {condition}")
        paths = []
        if artifact_root.is_dir() and artifact_root.resolve().is_relative_to(root.resolve()):
            for path in artifact_root.rglob("*"):
                if (
                    path.is_file()
                    and not path.is_symlink()
                    and path.resolve().is_relative_to(root.resolve())
                ):
                    paths.append(path)
                    if len(paths) == 30:
                        break
        for path in paths:
            relative = path.relative_to(root).as_posix()
            lines.append(f"- [{text(path.name)}]({quote(relative)})")
        if not paths:
            lines.append("No local output files recorded.")
        elif len(paths) == 30:
            lines.append("Listing limited to 30 files.")
        lines.append("")
    lines.extend(
        [
            "",
            "## Review",
            "",
            "- Artifact quality: NOT REVIEWED",
            "- Visual inspection: NOT ESTABLISHED",
            "- Security: NOT REVIEWED",
            "",
            "Update these statements only with actual review evidence.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evaluation_directory", type=Path)
    args = parser.parse_args()
    try:
        print(render(args.evaluation_directory.resolve()))
    except (OSError, ValueError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
