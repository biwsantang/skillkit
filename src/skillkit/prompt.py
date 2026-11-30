"""Delegate Agent Prompts operations to an explicitly selected reference CLI."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Register the reference CLI operations on a parser."""
    parser.add_argument("operation", choices=("validate", "read", "render", "resolve", "examples"))
    parser.add_argument("package", type=Path)
    parser.add_argument("--validator", type=Path, help="Path to trusted agent-prompts.mjs")
    parser.add_argument("--args", type=Path, help="JSON argument values for render")
    parser.add_argument("--inventory", type=Path, help="JSON capability inventory for resolve")


def run(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """Run the explicitly selected reference CLI without fetching it."""
    if args.args and args.operation != "render":
        parser.error("--args is only valid with render")
    if args.inventory and args.operation != "resolve":
        parser.error("--inventory is only valid with resolve")
    if args.operation == "resolve" and not args.inventory:
        parser.error("resolve requires --inventory")
    configured = args.validator or os.environ.get("AGENT_PROMPTS_CLI")
    if not configured or not Path(configured).is_file():
        print(
            "Agent Prompts validator unavailable: supply --validator or AGENT_PROMPTS_CLI.",
            file=sys.stderr,
        )
        return 2
    command = ["node", str(configured), args.operation, str(args.package)]
    for flag, value in (("--args", args.args), ("--inventory", args.inventory)):
        if value:
            command.extend((flag, str(value)))
    try:
        return subprocess.run(command, check=False).returncode
    except OSError as exc:
        print(f"Cannot run Agent Prompts validator: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    return run(parser.parse_args(argv), parser)
