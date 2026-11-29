"""Bounded hook discovery, partial compatibility checks and trusted fixture execution."""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

CODEX_EVENTS = frozenset(
    {
        "SessionStart",
        "SessionEnd",
        "UserPromptSubmit",
        "PreToolUse",
        "PermissionRequest",
        "PostToolUse",
        "PreCompact",
        "PostCompact",
        "SubagentStart",
        "SubagentStop",
        "Stop",
        "Interrupt",
        "PreModelRequest",
        "PostModelRequest",
    }
)
CLAUDE_EVENTS = frozenset(
    {
        "SessionStart",
        "SessionEnd",
        "Setup",
        "InstructionsLoaded",
        "UserPromptSubmit",
        "UserPromptExpansion",
        "PreSkillShellCommand",
        "MessageDisplay",
        "PreToolUse",
        "PermissionRequest",
        "PostToolUse",
        "PostToolUseFailure",
        "PostToolBatch",
        "PermissionDenied",
        "Notification",
        "SubagentStart",
        "SubagentStop",
        "TaskCreated",
        "TaskCompleted",
        "Stop",
        "StopFailure",
        "TeammateIdle",
        "ConfigChange",
        "CwdChanged",
        "DirectoryAdded",
        "FileChanged",
        "WorktreeCreate",
        "WorktreeRemove",
        "PreCompact",
        "PostCompact",
        "Elicitation",
        "ElicitationResult",
    }
)
CLAUDE_EVENT_MIN = {"PreSkillShellCommand": (2, 1, 332)}


class _UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node: Any, deep: bool = False) -> dict[Any, Any]:
        result: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError(f"invalid or duplicate frontmatter key: {key!r}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def _skill_frontmatter(text: str) -> tuple[Any, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise ValueError("unclosed skill frontmatter") from None
    front = "\n".join(lines[1:end])
    if not re.search(r"""(?m)^(?:hooks|'hooks'|"hooks")\s*:""", front):
        return None, text
    if len(front) > 1024 * 1024:
        raise ValueError("skill frontmatter exceeds 1 MiB")
    try:
        if any(isinstance(token, yaml.tokens.AliasToken) for token in yaml.scan(front)):
            raise ValueError("YAML aliases are not supported in hook inspection")
        data = yaml.load(front, Loader=_UniqueLoader)  # noqa: S506 — _UniqueLoader inherits SafeLoader.
    except yaml.YAMLError as exc:
        raise ValueError(f"invalid skill frontmatter: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("skill frontmatter must be a mapping")
    if "hooks" in data and not isinstance(data["hooks"], dict):
        raise ValueError("skill hooks must be an event mapping")
    if "hooks" not in data:
        return None, text
    node = yaml.compose(front, Loader=_UniqueLoader)
    for key_node, value_node in node.value:
        if key_node.value == "hooks":
            without = front[: key_node.start_mark.index] + front[value_node.end_mark.index :]
            return data["hooks"], "---\n" + without + "\n---\n" + "\n".join(lines[end + 1 :])
    raise ValueError("cannot locate skill hooks")


def _skill_hooks(path: Path) -> Any:
    return _skill_frontmatter(path.read_text(encoding="utf-8-sig"))[0]


def _inside(base: Path, value: str) -> Path:
    path = (base / value).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError(f"hook path escapes plugin: {value}")
    return path


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _collect_skill_hooks(base: Path, owner: Path, errors: list[str]) -> list[dict[str, Any]]:
    found = []
    for skill in sorted(base.glob("*/SKILL.md")):
        try:
            if not skill.resolve().is_relative_to(owner.resolve()):
                raise ValueError("skill path escapes scope")
            declared = _skill_hooks(skill)
            if declared is not None:
                found.append({"path": str(skill), "hooks": declared})
        except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
            errors.append(f"{skill}: {exc}")
    return found


def discover(root: Path, runtime: str) -> list[dict[str, Any]]:
    """Inspect plugin declarations; do not infer trust, installation or actual execution."""
    root = root.resolve()
    results = []
    for plugin in sorted((root / "plugins").iterdir()) if (root / "plugins").is_dir() else []:
        if not plugin.is_dir() or not plugin.resolve().is_relative_to(root):
            continue
        default = plugin / "hooks/hooks.json"
        manifest = plugin / (
            ".codex-plugin/plugin.json" if runtime == "codex" else ".claude-plugin/plugin.json"
        )
        portable = plugin / "plugin.json"
        sources: list[Any] = []
        errors: list[str] = []
        try:
            selected = portable if runtime == "codex" and portable.exists() else manifest
            if selected.exists() and not selected.resolve().is_relative_to(plugin.resolve()):
                raise ValueError("plugin manifest escapes plugin")
            if default.exists() and not default.resolve().is_relative_to(plugin.resolve()):
                raise ValueError("default hook file escapes plugin")
            data = _json(selected) if selected.exists() else {}
            if not isinstance(data, dict):
                raise ValueError("plugin manifest must be an object")
            if runtime == "codex" and portable.exists():
                extensions = data.get("extensions", {})
                if not isinstance(extensions, dict):
                    raise ValueError("extensions must be an object")
                overlay = extensions.get("com.openai")
                if overlay is None and manifest.exists():
                    overlay = _json(manifest)
                if overlay is not None and not isinstance(overlay, dict):
                    raise ValueError("OpenAI extension must be an object")
                declared = (overlay or {}).get("hooks")
            else:
                declared = data.get("hooks")
            if declared is None:
                sources = [default] if default.is_file() else []
            else:
                if runtime == "claude" and default.is_file():
                    sources.append(default)
                items = declared if isinstance(declared, list) else [declared]
                for item in items:
                    if isinstance(item, str) and item.startswith("./"):
                        sources.append(_inside(plugin, item))
                    elif isinstance(item, dict):
                        sources.append({"hooks": item} if runtime == "claude" else item)
                    else:
                        errors.append("hook declaration must be an inline object or ./ path")
        except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
            errors.append(str(exc))
        skill_sources = _collect_skill_hooks(plugin / "skills", plugin, errors)
        results.append(
            {
                "plugin": plugin.name,
                "runtime": runtime,
                "sources": sources,
                "skill_sources": skill_sources,
                "errors": errors,
            }
        )
    for folder in (".claude/skills", ".agents/skills"):
        errors = []
        skill_sources = _collect_skill_hooks(root / folder, root, errors)
        if skill_sources or errors:
            results.append(
                {
                    "plugin": folder,
                    "runtime": runtime,
                    "sources": [],
                    "skill_sources": skill_sources,
                    "errors": errors,
                }
            )
    return results


def lint(
    root: Path, runtime: str, version: str | None = None, target: str | None = None
) -> dict[str, Any]:
    """Validate common hook structure; unknown host-specific constructs stay unverified."""
    if runtime not in ("codex", "claude"):
        raise ValueError("runtime must be codex or claude")
    if version is not None and not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("runtime version must be major.minor.patch")
    version_parts = tuple(map(int, version.split("."))) if version else None
    inventory = discover(root, runtime)
    if target:
        parts = Path(target).parts
        if (
            len(parts) not in (2, 4)
            or parts[0] != "plugins"
            or (len(parts) == 4 and parts[2] != "skills")
        ):
            raise ValueError("target must be a plugin or skill directory")
        inventory = [item for item in inventory if item["plugin"] == parts[1]]
        if len(parts) == 4:
            selected = (root.resolve() / target / "SKILL.md").resolve()
            for item in inventory:
                item["skill_sources"] = [
                    s for s in item["skill_sources"] if Path(s["path"]).resolve() == selected
                ]
                prefix = str(root.resolve() / "plugins" / parts[1] / "skills") + "/"
                item["errors"] = [
                    error
                    for error in item["errors"]
                    if not error.startswith(prefix) or error.startswith(str(selected) + ":")
                ]
    findings = []
    checked = 0
    for item in inventory:
        for message in item["errors"]:
            findings.append({"plugin": item["plugin"], "severity": "error", "message": message})
        for skill_source in item["skill_sources"]:
            if runtime == "codex":
                findings.append(
                    {
                        "plugin": item["plugin"],
                        "severity": "unverified",
                        "message": f"{skill_source['path']}: skill-frontmatter hook registration is not documented for Codex",
                    }
                )
        configs = [
            (source, str(source) if isinstance(source, Path) else "inline plugin hooks")
            for source in item["sources"]
        ]
        configs.extend(
            ({"hooks": skill["hooks"]}, skill["path"]) for skill in item["skill_sources"]
        )
        for source, label in configs:
            try:
                data = _json(source) if isinstance(source, Path) else source
                if not isinstance(data, dict) or not isinstance(data.get("hooks"), dict):
                    raise ValueError("hook configuration must have a hooks object")
                checked += 1
                for event, groups in data["hooks"].items():
                    if not isinstance(event, str) or not event or not isinstance(groups, list):
                        raise ValueError("event names must map to lists")
                    if event not in (CODEX_EVENTS if runtime == "codex" else CLAUDE_EVENTS):
                        findings.append(
                            {
                                "plugin": item["plugin"],
                                "severity": "unverified",
                                "message": f"{event}: event not in the inspected {runtime} documentation snapshot; verify host version",
                            }
                        )
                    if runtime == "claude" and event in CLAUDE_EVENT_MIN:
                        minimum = CLAUDE_EVENT_MIN[event]
                        if version_parts is None or version_parts < minimum:
                            findings.append(
                                {
                                    "plugin": item["plugin"],
                                    "severity": "error" if version_parts else "unverified",
                                    "message": f"{event} requires Claude Code {'.'.join(map(str, minimum))} or later; target is {version or 'unspecified'}",
                                }
                            )
                    for group in groups:
                        if (
                            not isinstance(group, dict)
                            or not isinstance(group.get("hooks"), list)
                            or not group["hooks"]
                        ):
                            raise ValueError(f"{event}: group needs a nonempty hooks list")
                        if "matcher" in group and not isinstance(group["matcher"], str):
                            raise ValueError(f"{event}: matcher must be a string")
                        if (
                            runtime == "codex"
                            and event in ("UserPromptSubmit", "Stop")
                            and "matcher" in group
                        ):
                            findings.append(
                                {
                                    "plugin": item["plugin"],
                                    "severity": "unverified",
                                    "message": f"{event}: Codex documents matcher as ignored",
                                }
                            )
                        for handler in group["hooks"]:
                            if not isinstance(handler, dict) or not isinstance(
                                handler.get("type"), str
                            ):
                                raise ValueError(f"{event}: handler needs a type")
                            kind = handler["type"]
                            if kind == "command" and (
                                not isinstance(handler.get("command"), str)
                                or not handler["command"].strip()
                            ):
                                raise ValueError(f"{event}: command handler needs a command")
                            required = {
                                "prompt": ("prompt",),
                                "agent": ("prompt",),
                                "http": ("url",),
                                "mcp_tool": ("server", "tool"),
                            }.get(kind, ())
                            if any(
                                not isinstance(handler.get(key), str) or not handler[key].strip()
                                for key in required
                            ):
                                raise ValueError(
                                    f"{event}: {kind} handler needs nonempty {', '.join(required)}"
                                )
                            if "timeout" in handler and (
                                type(handler["timeout"]) not in (int, float)
                                or handler["timeout"] <= 0
                            ):
                                raise ValueError(f"{event}: timeout must be a positive number")
                            if (
                                runtime == "claude"
                                and "onFailure" in handler
                                and kind in ("command", "http", "mcp_tool")
                            ):
                                if handler["onFailure"] not in ("continue", "block"):
                                    raise ValueError(
                                        f"{event}: onFailure must be continue or block"
                                    )
                                minimum = (2, 1, 328) if kind == "mcp_tool" else (2, 1, 295)
                                if version_parts is None or version_parts < minimum:
                                    findings.append(
                                        {
                                            "plugin": item["plugin"],
                                            "severity": "error" if version_parts else "unverified",
                                            "message": f"{event}: {kind} onFailure requires Claude Code {'.'.join(map(str, minimum))} or later; target is {version or 'unspecified'}",
                                        }
                                    )
                            if runtime == "codex" and kind in ("prompt", "agent"):
                                findings.append(
                                    {
                                        "plugin": item["plugin"],
                                        "severity": "unverified",
                                        "message": f"{event}: Codex documents {kind} handlers as parsed but skipped",
                                    }
                                )
                            elif (
                                runtime == "codex" and event == "SessionEnd" and kind == "mcp_tool"
                            ):
                                findings.append(
                                    {
                                        "plugin": item["plugin"],
                                        "severity": "unverified",
                                        "message": f"{event}: Codex does not support MCP tool handlers",
                                    }
                                )
                            elif runtime == "claude" and (
                                (event == "SessionStart" and kind not in ("command", "mcp_tool"))
                                or (event == "Setup" and kind != "command")
                            ):
                                findings.append(
                                    {
                                        "plugin": item["plugin"],
                                        "severity": "unverified",
                                        "message": f"{event}: Claude documents {kind} handlers as unsupported for this event",
                                    }
                                )
                            elif kind != "command":
                                findings.append(
                                    {
                                        "plugin": item["plugin"],
                                        "severity": "unverified",
                                        "message": f"{event}: {kind} handler needs runtime-specific verification",
                                    }
                                )
            except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
                findings.append(
                    {"plugin": item["plugin"], "severity": "error", "message": f"{label}: {exc}"}
                )
    serial = [
        {**i, "sources": [str(s) if isinstance(s, Path) else s for s in i["sources"]]}
        for i in inventory
    ]
    return {
        "runtime": runtime,
        "runtime_version": version,
        "version_coverage": "PARTIAL",
        "inventory": serial,
        "checked": checked,
        "findings": findings,
        "event_compatibility": "NOT_VERIFIED",
        "registration": "NOT_VERIFIED",
    }


def run_fixture(command: list[str], payload: Any, timeout: float = 5.0) -> dict[str, Any]:
    """Run a trusted argv with JSON stdin in a fresh temp cwd. This is not a sandbox."""
    if not command or not all(isinstance(x, str) and x for x in command):
        raise ValueError("command must be a nonempty array of strings")
    if not 0 < timeout <= 30:
        raise ValueError("timeout must be greater than zero and at most 30 seconds")
    with (
        tempfile.TemporaryDirectory(prefix="skillkit-hook-fixture-") as cwd,
        tempfile.TemporaryFile() as stdout,
        tempfile.TemporaryFile() as stderr,
    ):
        proc = subprocess.Popen(
            command,
            cwd=cwd,
            stdin=subprocess.PIPE,
            stdout=stdout,
            stderr=stderr,
            start_new_session=True,
            env={"PATH": os.defpath, "HOME": cwd, "TMPDIR": cwd},
        )
        try:
            proc.communicate(json.dumps(payload).encode("utf-8"), timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            with suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()
            timed_out = True
        stdout.seek(0, 2)
        out_size = stdout.tell()
        stderr.seek(0, 2)
        err_size = stderr.tell()
        stdout.seek(0)
        stderr.seek(0)
        limit = 65536
        return {
            "exit_code": proc.returncode,
            "timeout": timed_out,
            "stdout": stdout.read(limit).decode("utf-8", errors="replace"),
            "stderr": stderr.read(limit).decode("utf-8", errors="replace"),
            "output_truncated": out_size > limit or err_size > limit,
            "registration": "NOT_VERIFIED",
        }


def evaluate_fixture(command: list[str], fixture: Any, timeout: float = 5.0) -> dict[str, Any]:
    if (
        not isinstance(fixture, dict)
        or set(fixture) != {"input", "expect"}
        or not isinstance(fixture["expect"], dict)
    ):
        raise ValueError("fixture needs input and expect objects")
    expect = fixture["expect"]
    if not expect or set(expect) - {"exit_code", "stdout_contains", "stdout_json", "timeout"}:
        raise ValueError(
            "expect needs supported assertions: exit_code, stdout_contains, stdout_json, timeout"
        )
    if "exit_code" in expect and type(expect["exit_code"]) is not int:
        raise ValueError("expected exit_code must be an integer")
    if "stdout_contains" in expect and not isinstance(expect["stdout_contains"], str):
        raise ValueError("expected stdout_contains must be a string")
    if "timeout" in expect and not isinstance(expect["timeout"], bool):
        raise ValueError("expected timeout must be a boolean")
    result = run_fixture(command, fixture["input"], timeout)
    checks = {}
    for key, value in expect.items():
        if key == "stdout_contains":
            checks[key] = value in result["stdout"]
        elif key == "stdout_json":
            try:
                checks[key] = json.loads(result["stdout"]) == value
            except ValueError:
                checks[key] = False
        else:
            checks[key] = result[key] == value
    result["checks"] = checks
    result["passed"] = all(checks.values()) and not result["output_truncated"]
    return result
