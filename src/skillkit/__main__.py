"""Package entry point for the CLI and portable marketplace action."""

import json
import os
import sys
from pathlib import Path
from typing import Any

if len(sys.argv) > 1 and sys.argv[1] == "marketplace":
    from . import marketplace, output, policy

    root = Path(os.environ.get("MARKETPLACE_ROOT", os.getcwd())).resolve()
    target = os.environ.get("MARKETPLACE_TARGET")
    explicit_policy = os.environ.get("MARKETPLACE_VALIDATION_POLICY")
    portable = os.environ.get("MARKETPLACE_PORTABLE_DEFAULTS") == "true"
    selected_policy = explicit_policy or (None if portable else policy.discover(root))
    result = marketplace.run(root, target=target, policy=selected_policy)
    print(result["output"], end="")
    records = output.from_marketplace(result.get("records", []))
    if os.environ.get("MARKETPLACE_ANNOTATIONS") == "true":
        for line in output.github(records, root, Path.cwd()):
            print(line)
    if os.environ.get("MARKETPLACE_SARIF"):
        Path(os.environ["MARKETPLACE_SARIF"]).write_text(
            json.dumps(output.sarif(records, root, Path.cwd()), indent=2) + "\n", encoding="utf-8"
        )
    if os.environ.get("MARKETPLACE_COMMENT_TOKEN"):
        from . import comment

        run_url = f"{os.environ.get('GITHUB_SERVER_URL', '')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
        print(
            comment.publish(
                comment.build_body(result, run_url if os.environ.get("GITHUB_RUN_ID") else ""),
                os.environ,
            )
        )
    report: dict[str, Any] = {
        "version": 1,
        "command": "check",
        "scope": "targeted" if target else "marketplace",
        "targets": [target] if target else None,
        "checks": list(marketplace.checks([result], [target] if target else None).values()),
    }
    report["checks"] += [
        {"name": name, "status": "NOT_RUN", "detail": "Not evaluated by marketplace action."}
        for name in ("cross_skill", "links", "behavior", "security")
    ]
    if os.environ.get("MARKETPLACE_REPORT"):
        Path(os.environ["MARKETPLACE_REPORT"]).write_text(json.dumps(report, indent=2) + "\n")
    sys.exit(result["exit_code"])

from .core import main

sys.exit(main())
