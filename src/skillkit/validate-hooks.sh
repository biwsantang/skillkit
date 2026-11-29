#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="${MARKETPLACE_ROOT:-$PWD}"

cd "$ROOT_DIR"

python3 - <<'PY'
from __future__ import annotations

import os
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path.cwd()
HOOKS_REQUIRING_MATCHER = {"PostToolUse", "PreCompact", "PostCompact"}
PLUGIN_ROOT_RE = re.compile(r"\$plugin_root/hooks/([A-Za-z0-9_.-]+\.py)")


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def validate_hook_manifest(path: Path, errors: list[str]) -> list[Path]:
    plugin_dir = path.parents[1]
    rel = path.relative_to(ROOT)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(errors, f"{rel}: invalid JSON: {exc}")
        return []

    hooks = data.get("hooks")
    if not isinstance(hooks, dict) or not hooks:
        fail(errors, f"{rel}: top-level 'hooks' must be a non-empty object")
        return []

    referenced_scripts: list[Path] = []
    for event_name, groups in hooks.items():
        if not isinstance(event_name, str) or not event_name:
            fail(errors, f"{rel}: hook event names must be non-empty strings")
            continue
        if not isinstance(groups, list):
            fail(errors, f"{rel}: event {event_name} must be a list")
            continue

        for group_index, group in enumerate(groups):
            if not isinstance(group, dict):
                fail(errors, f"{rel}: event {event_name} group #{group_index} must be an object")
                continue
            if event_name in HOOKS_REQUIRING_MATCHER and "matcher" not in group:
                fail(errors, f"{rel}: event {event_name} group #{group_index} must define matcher")
            group_hooks = group.get("hooks")
            if not isinstance(group_hooks, list) or not group_hooks:
                fail(errors, f"{rel}: event {event_name} group #{group_index} must contain hooks")
                continue

            for hook_index, hook in enumerate(group_hooks):
                where = f"{rel}: event {event_name} group #{group_index} hook #{hook_index}"
                if not isinstance(hook, dict):
                    fail(errors, f"{where} must be an object")
                    continue
                if hook.get("type") != "command":
                    fail(errors, f"{where} type must be 'command'")
                command = hook.get("command")
                if not isinstance(command, str) or not command:
                    fail(errors, f"{where} must define a non-empty command")
                    continue
                timeout = hook.get("timeout")
                if not isinstance(timeout, int) or timeout < 1 or timeout > 10:
                    fail(errors, f"{where} timeout must be an integer from 1 to 10")
                if "PLUGIN_ROOT" not in command or "CLAUDE_PLUGIN_ROOT" not in command:
                    fail(errors, f"{where} command must support both PLUGIN_ROOT and CLAUDE_PLUGIN_ROOT")
                if "exec python3" not in command:
                    fail(errors, f"{where} command must exec python3 for hook helpers")
                script_matches = PLUGIN_ROOT_RE.findall(command)
                if not script_matches:
                    fail(errors, f"{where} command must reference $plugin_root/hooks/<helper>.py")
                    continue
                for script_name in script_matches:
                    script_path = plugin_dir / "hooks" / script_name
                    if not script_path.is_file():
                        fail(errors, f"{where} references missing script {script_path.relative_to(ROOT)}")
                    else:
                        referenced_scripts.append(script_path)
    return referenced_scripts


def syntax_compile(script: Path, errors: list[str]) -> None:
    try:
        source = script.read_text(encoding="utf-8")
        compile(source, str(script), "exec")
    except SyntaxError as exc:
        fail(errors, f"{script.relative_to(ROOT)}: syntax compile failed: {exc}")
    except OSError as exc:
        fail(errors, f"{script.relative_to(ROOT)}: cannot read script: {exc}")


def main() -> int:
    errors: list[str] = []
    # Platform-specific manifests (e.g. codex.json) need the same validation
    # as the default Claude hooks.json, including referenced helper coverage.
    hook_manifests = sorted(ROOT.glob(os.environ.get("MARKETPLACE_PLUGIN_DIRECTORY", "plugins") + "/*/hooks/*.json"))
    all_hook_scripts = sorted(ROOT.glob(os.environ.get("MARKETPLACE_PLUGIN_DIRECTORY", "plugins") + "/*/hooks/*.py"))

    referenced: set[Path] = set()
    for manifest in hook_manifests:
        referenced.update(validate_hook_manifest(manifest, errors))

    for script in all_hook_scripts:
        syntax_compile(script, errors)

    for script in all_hook_scripts:
        if script not in referenced:
            fail(errors, f"{script.relative_to(ROOT)}: hook script is not referenced by hooks.json")

    if errors:
        print("Hook validation failed:")
        for message in errors:
            print(f"  - {message}")
        return 1

    print(f"Validated {len(hook_manifests)} hook manifest(s) and {len(all_hook_scripts)} hook script(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
PY
