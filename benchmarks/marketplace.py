"""Generate a temporary marketplace and time a deterministic local check.

Example: uv run python benchmarks/marketplace.py --skills 100
Network checks are disabled. This is an end-to-end measurement, not a
microbenchmark or a guarantee on another machine.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills", type=int, choices=(100, 1000, 10000), default=100)
    parser.add_argument(
        "--skip-host",
        action="store_true",
        help="exclude the managed host validator to isolate core performance",
    )
    parser.add_argument(
        "--profile", type=Path, help="write Python cProfile data for the check to this path"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="skillkit-benchmark-") as tmp:
        root = Path(tmp)
        plugin = root / "plugins" / "bench"
        for client in (".codex-plugin", ".claude-plugin"):
            path = plugin / client / "plugin.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps({"name": "bench", "version": "1.0.0", "skills": "./skills/"})
            )
        for i in range(args.skills):
            name = f"skill-{i:05d}"
            target = plugin / "skills" / name / "SKILL.md"
            target.parent.mkdir(parents=True)
            target.write_text(
                f"---\nname: {name}\ndescription: Use when running benchmark {i}.\n---\nPerform the task.\n"
            )
        for file, source in (
            (
                root / ".agents/plugins/marketplace.json",
                {"source": "local", "path": "./plugins/bench"},
            ),
            (root / ".claude-plugin/marketplace.json", "./plugins/bench"),
        ):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps({"plugins": [{"name": "bench", "source": source}]}))
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
        env = dict(
            os.environ,
            GIT_AUTHOR_NAME="Benchmark",
            GIT_AUTHOR_EMAIL="benchmark@localhost",
            GIT_COMMITTER_NAME="Benchmark",
            GIT_COMMITTER_EMAIL="benchmark@localhost",
        )
        subprocess.run(["git", "-C", str(root), "commit", "-qm", "fixture"], env=env, check=True)
        start = time.perf_counter()
        command = [
            sys.executable,
            "-m",
            "skillkit",
            "--root",
            str(root),
            "check",
            "--skip-prose",
            "--format",
            "json",
        ]
        if args.profile:
            command = [
                sys.executable,
                "-m",
                "cProfile",
                "-o",
                str(args.profile.resolve()),
                *command[1:],
            ]
        if args.skip_host:
            command.extend(["--rule", "agnix=off"])
        result = subprocess.run(command, capture_output=True, text=True)
        duration = time.perf_counter() - start
        print(
            json.dumps(
                {
                    "skills": args.skills,
                    "seconds": round(duration, 3),
                    "exit_code": result.returncode,
                    "scope": "offline check",
                    "host_check": not args.skip_host,
                }
            )
        )
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            try:
                report = json.loads(result.stdout)
                for check in report.get("checks", []):
                    if check.get("status") in ("ERROR", "FAIL"):
                        print(
                            json.dumps(
                                {
                                    "check": check.get("name"),
                                    "status": check.get("status"),
                                    "findings": check.get("findings", [])[:5],
                                }
                            ),
                            file=sys.stderr,
                        )
            except (ValueError, AttributeError):
                print(result.stdout[-2000:], file=sys.stderr)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
