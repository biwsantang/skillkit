"""Normalize only observations supported by each agent trace."""

import json
import shlex


def _codex_exact_read(records, expected_path, expected_content):
    """Recognize only an exact completed file read, never infer skill selection."""
    for record in records:
        item = record.get("item", {})
        if (
            not isinstance(item, dict)
            or record.get("type") != "item.completed"
            or item.get("type") != "command_execution"
            or item.get("exit_code") != 0
        ):
            continue
        try:
            parts = shlex.split(item.get("command", ""))
            if (
                len(parts) == 3
                and parts[0] in ("/bin/sh", "sh", "/bin/bash", "bash")
                and parts[1] in ("-c", "-lc")
            ):
                parts = shlex.split(parts[2])
            direct_read = len(parts) == 2 and parts[0] == "/bin/cat" and parts[1] == expected_path
            if (
                expected_path
                and expected_content is not None
                and direct_read
                and item.get("aggregated_output") == expected_content
            ):
                return True
        except (ValueError, TypeError):
            continue
    return None


def parse_trace(text, agent, skill, expected_path=None, expected_content=None, peer_skills=()):
    records = []
    try:
        records = [json.loads(line) for line in text.splitlines() if line.strip()]
    except json.JSONDecodeError:
        return {
            "loaded": None,
            "selected": None,
            "complete": False,
            "contamination": ["malformed trace"],
        }
    if not all(isinstance(record, dict) for record in records):
        return {
            "loaded": None,
            "selected": None,
            "complete": False,
            "contamination": ["invalid trace record"],
        }
    loaded = None
    read_observed = None
    selected = None
    selected_skills = set()
    observed_models = set()
    contamination = []
    if agent == "codex":
        read_observed = _codex_exact_read(records, expected_path, expected_content)
        complete = any(r.get("type") == "turn.completed" for r in records)
    else:
        calls, reads, success = {}, set(), set()
        if not any(
            r.get("type") == "system"
            and r.get("subtype") == "init"
            and isinstance(r.get("skills"), list)
            for r in records
        ):
            contamination.append("missing skill inventory")
        for record in records:
            if (
                record.get("type") == "system"
                and record.get("subtype") == "init"
                and isinstance(record.get("model"), str)
            ):
                observed_models.add(record["model"])
            if record.get("type") == "result" and isinstance(record.get("modelUsage"), dict):
                observed_models.update(record["modelUsage"])
            if record.get("type") == "system":
                names = list(record.get("skills", []) or [])
                names += [
                    c.get("name", "") for c in (record.get("commands") or []) if isinstance(c, dict)
                ]
                if any(isinstance(n, str) and n.startswith("anthropic-skills:") for n in names):
                    contamination.append("account-synced skills exposed")
            message = record.get("message", {})
            content = message.get("content", []) if isinstance(message, dict) else []
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                args = block.get("input", {})
                if (
                    record.get("type") == "assistant"
                    and block.get("type") == "tool_use"
                    and isinstance(args, dict)
                ):
                    used = str(args.get("skill", "")).split(":")[-1]
                    path = str(args.get("file_path", "")).removeprefix("./")
                    expected = f".claude/skills/{skill}/SKILL.md"
                    if block.get("name") == "Skill" and block.get("id"):
                        calls[block["id"]] = used
                    if block.get("name") == "Read" and (
                        path == expected or path.endswith("/" + expected)
                    ):
                        reads.add(block.get("id"))
                if (
                    record.get("type") == "user"
                    and block.get("type") == "tool_result"
                    and not block.get("is_error", False)
                ):
                    success.add(block.get("tool_use_id"))
        observed = {name for call_id, name in calls.items() if call_id in success}
        selected_skills = observed
        unexpected = observed - {skill, *peer_skills}
        contamination.extend("unrelated skill invoked: " + name for name in sorted(unexpected))
        if len(observed) == 1:
            selected = next(iter(observed))
        if skill in observed:
            loaded = True
        if (reads - {None}) & success:
            read_observed = True
        complete = any(
            r.get("type") == "result"
            and r.get("subtype") == "success"
            and not r.get("is_error", False)
            for r in records
        )
    limitations = (
        ["JSON stream does not establish complete skill selection coverage"]
        if agent == "codex"
        else [
            "Skill tool calls do not cover direct slash-command expansion",
            "tool-result stream does not establish complete skill selection coverage",
        ]
    )
    return {
        "loaded": loaded,
        "selected": selected,
        "selected_skills": sorted(selected_skills),
        "read_observed": read_observed,
        "complete": complete,
        "contamination": sorted(set(contamination)),
        "observed_models": sorted(observed_models),
        "selection_coverage": "partial",
        "selection_limitations": limitations,
    }


def activation_observation(evidence, target):
    """Describe observed selection without inferring an unobserved absence."""
    if not evidence.get("complete") or evidence.get("contamination"):
        return {
            "state": "UNKNOWN",
            "absence_proven": False,
            "reason": "trace incomplete or contaminated",
        }
    selected_skills = evidence.get("selected_skills", [])
    if target in selected_skills or evidence.get("selected") == target:
        return {"state": "TARGET_SELECTED", "absence_proven": False}
    if len(selected_skills) > 1:
        return {
            "state": "OTHER_SKILLS_SELECTED",
            "skills": selected_skills,
            "absence_proven": False,
        }
    if evidence.get("selected") is not None:
        return {"state": "OTHER_SELECTED", "skill": evidence["selected"], "absence_proven": False}
    if evidence.get("read_observed"):
        return {
            "state": "TARGET_READ",
            "absence_proven": False,
            "reason": "read does not establish native selection",
        }
    return {
        "state": "UNOBSERVED",
        "absence_proven": False,
        "reason": "trace does not establish selection coverage",
    }
