#!/usr/bin/env python3
"""Repo-scoped scaffolding and structural checks for marketplace plugins and skills.

Repository identity (developer name, URL, licence, brand colour, logo) comes
from an optional `.skillkit.json` at the repository root; see `load_config`.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_skill_links


def slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    normalized = re.sub(r"-+", "-", normalized)
    if not normalized or len(normalized) > 64:
        raise SystemExit("name must normalize to 1-64 lowercase kebab-case characters")
    return normalized


def yaml_scalar(value: str, field: str = "description") -> str:
    """Quote user-supplied frontmatter without requiring a YAML dependency."""
    if not value.strip() or "\n" in value or "\r" in value:
        raise SystemExit(f"{field} must be a nonempty single line")
    return json.dumps(value, ensure_ascii=False)


def safe_filename(value: str) -> str:
    if (
        Path(value).name != value
        or value in {".", ".."}
        or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*\.md", value)
    ):
        raise SystemExit("filename must be a lowercase .md basename without path separators")
    return value


def repo_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "plugins").is_dir() and (candidate / "README.md").is_file():
            return candidate
    raise SystemExit(
        "run inside a marketplace repository (a directory with plugins/ and README.md)"
    )


CONFIG_FILE = ".skillkit.json"
CONFIG_KEYS = {
    "repository-name",
    "developer-name",
    "repository-url",
    "license",
    "keywords",
    "brand-color",
    "logo",
}


def load_config(root: Path) -> dict:
    """Read optional repository settings from a data-only `.skillkit.json`.

    Without the file the scaffold is organisation-neutral: the developer name is
    the repository directory name and no repository URL, brand colour or logo is
    written into generated manifests.
    """
    path = root / CONFIG_FILE
    config: dict = {}
    if path.is_file():
        try:
            config = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise SystemExit(f"{CONFIG_FILE} is not valid JSON: {exc}") from exc
        if not isinstance(config, dict) or set(config) - CONFIG_KEYS - {"$schema", "lint", "prose"}:
            raise SystemExit(
                f"{CONFIG_FILE} must be an object using only: {', '.join(sorted(CONFIG_KEYS))}"
            )
        if "lint" in config and not isinstance(config["lint"], dict):
            raise SystemExit(f"{CONFIG_FILE}: lint must be an object")
        if "prose" in config and not isinstance(config["prose"], dict):
            raise SystemExit(f"{CONFIG_FILE}: prose must be an object")
        for key in CONFIG_KEYS - {"keywords"}:
            if key in config and not isinstance(config[key], str):
                raise SystemExit(f"{CONFIG_FILE}: {key} must be a string")
        if not isinstance(config.get("keywords", []), list) or not all(
            isinstance(k, str) for k in config.get("keywords", [])
        ):
            raise SystemExit(f"{CONFIG_FILE}: keywords must be a list of strings")
        logo = config.get("logo")
        if logo is not None and (
            logo.startswith("/") or ".." in Path(logo).parts or not logo.endswith(".svg")
        ):
            raise SystemExit(f"{CONFIG_FILE}: logo must be a repository-relative .svg path")
    return {
        "repository-name": config.get("repository-name"),
        "developer-name": config.get("developer-name", root.name),
        "repository-url": config.get("repository-url"),
        "license": config.get("license", "Apache-2.0"),
        "keywords": config.get("keywords", []),
        "brand-color": config.get("brand-color"),
        "logo": config.get("logo"),
    }


def authoring_path(root: Path, plugin: str, skill: str | None, kind: str) -> Path:
    """Resolve repository authoring paths without requiring the Skillkit CLI."""
    config_path = root / CONFIG_FILE
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.is_file() else {}
    lint = config.get("lint", {})
    if lint.get("layout", "inline") != "separate":
        base = root / "plugins" / plugin
        if skill:
            base = base / "skills" / skill
        return base / "maintainer" / ("contract.md" if kind == "specs" else "MAINTAINER.md")
    folder = lint.get(f"{kind}-folder", kind)
    if not isinstance(folder, str) or Path(folder).is_absolute() or ".." in Path(folder).parts:
        raise SystemExit(f"invalid {kind}-folder")
    base = root / folder / plugin
    return base / (f"{skill}.md" if skill else "index.md")


def ensure_repo(root: Path) -> None:
    expected = load_config(root)["repository-name"]
    if expected is None:
        return
    if root.name == expected or any(parent.name == expected for parent in root.parents):
        return
    raise SystemExit(f"unexpected repo root: {root}")


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def require(path: Path, message: str) -> None:
    if not path.exists():
        raise SystemExit(message)


def print_plan(*paths: Path) -> None:
    for path in paths:
        print(f"would create: {path}")


def command_check_repo(_: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    print(root)


def command_plugin(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    config = load_config(root)
    plugin_name = slug(args.name)
    plugin_dir = root / "plugins" / plugin_name
    if plugin_dir.exists():
        raise SystemExit(f"plugin already exists: {plugin_dir}")
    logo_source = config["logo"]
    logo_name = Path(logo_source).name if logo_source else None

    if args.dry_run:
        planned = [
            plugin_dir / ".codex-plugin" / "plugin.json",
            plugin_dir / ".claude-plugin" / "plugin.json",
            plugin_dir / "maintainer" / "MAINTAINER.md",
        ]
        if logo_name:
            planned.append(plugin_dir / "assets" / logo_name)
        print_plan(*planned, plugin_dir / "skills")
        return

    skill_dir = plugin_dir / "skills"
    asset_dir = plugin_dir / "assets"
    skill_dir.mkdir(parents=True, exist_ok=True)

    has_logo = False
    if logo_name:
        source_logo = root / logo_source
        if source_logo.is_file() and not source_logo.is_symlink():
            asset_dir.mkdir(parents=True, exist_ok=True)
            target_logo = asset_dir / logo_name
            if not target_logo.exists():
                shutil.copyfile(source_logo, target_logo)
            has_logo = True

    common = {
        "name": plugin_name,
        "version": "0.1.0",
        "description": args.description,
        "author": {"name": config["developer-name"]},
        **({"repository": config["repository-url"]} if config["repository-url"] else {}),
        "license": config["license"],
        "keywords": [*config["keywords"], plugin_name],
        "skills": "./skills/",
    }
    interface = {
        "displayName": args.display_name or plugin_name.replace("-", " ").title(),
        "shortDescription": args.short_description or args.description[:80],
        "longDescription": args.description,
        "developerName": config["developer-name"],
        "category": args.category,
        "capabilities": args.capability or ["Read"],
        "defaultPrompt": [args.default_prompt],
    }
    if config["brand-color"]:
        interface["brandColor"] = config["brand-color"]
    if has_logo:
        interface["composerIcon"] = interface["logo"] = f"./assets/{logo_name}"
    codex = {**common, "interface": interface}
    write_json(plugin_dir / ".codex-plugin" / "plugin.json", codex)
    write_json(plugin_dir / ".claude-plugin" / "plugin.json", common)
    command_plugin_maintainer(argparse.Namespace(plugin=plugin_name, dry_run=False))
    print(plugin_dir.relative_to(root))


def command_skill(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    plugin_name = slug(args.plugin)
    skill_name = slug(args.name)
    plugin_dir = root / "plugins" / plugin_name
    if not plugin_dir.is_dir():
        raise SystemExit(f"plugin does not exist: {plugin_dir}")
    skill_dir = plugin_dir / "skills" / skill_name
    if skill_dir.exists():
        raise SystemExit(f"skill already exists: {skill_dir}")
    support = set(args.support or [])
    if args.knowledge:
        support.add("knowledge")
    paths = [skill_dir / "SKILL.md", authoring_path(root, plugin_name, skill_name, "docs")]
    if "knowledge" in support:
        paths.append(skill_dir / "references" / "domain-guide.md")
    if args.dry_run:
        print_plan(*paths)
        return
    license_value = yaml_scalar(load_config(root)["license"], "license")
    skill_dir.mkdir(parents=True, exist_ok=True)

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        shapes = {
            "workflow": "Describe the outcome, evidence to gather, decisions, exceptions, and how to verify completion.",
            "tool": "Describe inputs, the authorized action, outputs, verification, and failure handling.",
            "knowledge": "Describe the source boundary, concepts, lookup path, and when to refresh the knowledge.",
        }
        body = shapes.get(args.type) or (
            "Match the instruction shape to the task: ordered gates for fragile actions, "
            "evidence and judgment criteria for reviews, or a retrieval map for reference knowledge."
        )
        if "knowledge" in support:
            body += "\n\nFor domain-specific decisions, read [domain guide](references/domain-guide.md)."
        if "tool" in support:
            body += "\n\nTODO(skillkit): Describe the actual tool inputs, outputs, errors, and side effects."
        if "verification" in support:
            body += "\n\nTODO(skillkit): Describe observable verification and unverified outcomes."
        skill_md.write_text(
            "\n".join(
                [
                    "---",
                    f"name: {skill_name}",
                    f"description: {yaml_scalar(args.description)}",
                    f"license: {license_value}",
                    "---",
                    "",
                    f"# {skill_name.replace('-', ' ').title()}",
                    "",
                    "TODO(skillkit): Describe the user outcome, scope boundary, and completion evidence.",
                    "",
                    f"TODO(skillkit): {body}",
                    "",
                ]
            ),
            encoding="utf-8",
        )
    if "knowledge" in support:
        reference = skill_dir / "references" / "domain-guide.md"
        reference.parent.mkdir(parents=True, exist_ok=True)
        reference.write_text(
            "# Domain guide\n\nTODO(skillkit): Explain concepts, decisions, examples, "
            "exceptions, and evidence needed for this skill.\n",
            encoding="utf-8",
        )
    command_skill_maintainer(
        argparse.Namespace(skill_id=f"{plugin_name}/{skill_name}", dry_run=False)
    )
    print(skill_dir.relative_to(root))


def resolve_skill_dir(root: Path, skill_id: str) -> tuple[str, str, Path]:
    if "/" not in skill_id:
        raise SystemExit("skill id must be <plugin-name>/<skill-name>")
    plugin_name, skill_name = [slug(part) for part in skill_id.split("/", 1)]
    skill_dir = root / "plugins" / plugin_name / "skills" / skill_name
    if not skill_dir.is_dir():
        raise SystemExit(f"skill does not exist: {skill_dir}")
    return plugin_name, skill_name, skill_dir


def resolve_plugin_dir(root: Path, plugin_name: str) -> tuple[str, Path]:
    normalized_name = slug(plugin_name)
    plugin_dir = root / "plugins" / normalized_name
    if not plugin_dir.is_dir():
        raise SystemExit(f"plugin does not exist: {plugin_dir}")
    return normalized_name, plugin_dir


def command_extraction_matrix(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    _plugin_name, _skill_name, skill_dir = resolve_skill_dir(root, args.skill_id)

    filename = safe_filename(args.filename)
    evidence_dir = skill_dir / "maintainer" / "evidence"
    matrix_path = evidence_dir / filename
    if matrix_path.exists() and not args.force:
        raise SystemExit(f"extraction matrix already exists: {matrix_path}")

    if args.dry_run:
        print_plan(matrix_path)
        return
    evidence_dir.mkdir(parents=True, exist_ok=True)

    matrix_path.write_text(
        "\n".join(
            [
                "# Source Extraction Matrix",
                "",
                "Maintainer evidence for broad or multi-source synthesis. Replace placeholders before committing; do not route this file from SKILL.md.",
                "",
                "| Source file/path | Behavior or format extracted | Target location | Kept/adapted/dropped | Reason | Test prompt |",
                "| --- | --- | --- | --- | --- | --- |",
                "| `<repo>@<ref>:<path>` | Concrete output contract, validation gate, template, script idea, vocabulary/tell list, grammar/register rule, or prompt pattern | `SKILL.md`, `references/<file>.md`, `scripts/<file>`, the configured authoring guide, or `not used` | kept/adapted/dropped | Why this choice is correct for this repository | User-style prompt that exercises or rejects this behavior |",
                "",
                "## Review Gate",
                "",
                "- [ ] Every major upstream preserves at least one concrete mechanism or explains why it was dropped.",
                "- [ ] Compact `SKILL.md` routes to selective references instead of losing source-specific behavior.",
                "- [ ] Output contracts, scoring gates, vocabulary/tell lists, grammar/register rules, and templates are not collapsed into generic nouns.",
                "- [ ] Regression prompts exercise the adapted upstream behavior.",
                "- [ ] Provenance notes match the keep/adapt/drop decisions above.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(matrix_path.relative_to(root))


def contract_template(skill_name: str) -> str:
    """The behavior contract skeleton. `evaluate-skill` reads these headings and the scenario format."""
    return "\n".join(
        [
            f"# Behavior Contract: {skill_name}",
            "",
            "Maintainer evidence. Do not route this file from SKILL.md. Replace every placeholder with what the user agreed.",
            "",
            "## Purpose",
            "",
            "The problem, who has it, the outcome they want, and the repeated failure a no-skill baseline shows (or a hypothesis).",
            "",
            "## Scope",
            "",
            "What the skill will do, and what it will not do.",
            "",
            "## Activation",
            "",
            "- Should trigger: <request>",
            "- Should not trigger: <request>",
            "",
            "## Expected behavior",
            "",
            "The main path, the decisions on it, and the branches.",
            "",
            "## Expected result",
            "",
            "One realistic example of the final answer or artifact. Label it as an example, not a real result.",
            "",
            "## Exceptions",
            "",
            "What happens when input is missing, evidence conflicts, a tool fails, or the task is out of scope.",
            "",
            "## Acceptance scenarios",
            "",
            "```text",
            "Scenario: <normal case> [normal]",
            "Given <starting state>",
            "When <the user asks>",
            "Then <what the agent does and returns>",
            "",
            "Scenario: <exception case> [exception]",
            "Given <input is missing or conflicting>",
            "When <the user asks>",
            "Then <how the agent handles it>",
            "",
            "Scenario: <unrelated request> [no-activation]",
            "Given <any state>",
            "When <a request this skill must not handle>",
            "Then <the skill does not activate>",
            "```",
            "",
            "## Open decisions",
            "",
            "Assumptions the user must confirm, each with your recommendation.",
            "",
        ]
    )


def command_contract(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    plugin_name, skill_name, _skill_dir = resolve_skill_dir(root, args.skill_id)
    contract_path = authoring_path(root, plugin_name, skill_name, "specs")
    if contract_path.exists():
        raise SystemExit(f"contract already exists: {contract_path}")
    if args.dry_run:
        print_plan(contract_path)
        return
    contract_path.parent.mkdir(parents=True, exist_ok=True)
    contract_path.write_text(contract_template(skill_name), encoding="utf-8")
    print(contract_path.relative_to(root))


def command_skill_maintainer(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    plugin_name, skill_name, _skill_dir = resolve_skill_dir(root, args.skill_id)

    maintainer_path = authoring_path(root, plugin_name, skill_name, "docs")
    maintainer_dir = maintainer_path.parent
    if maintainer_path.exists():
        raise SystemExit(f"maintainer guide already exists: {maintainer_path}")
    if args.dry_run:
        print_plan(maintainer_path)
        return
    maintainer_dir.mkdir(parents=True, exist_ok=True)

    maintainer_path.write_text(
        "\n".join(
            [
                "---",
                "provenance: original",
                f"reviewed: {date.today().isoformat()}",
                "---",
                "",
                "# Maintainer Guide",
                "",
                "> Maintainer-only evidence. Do not route this file from `SKILL.md`.",
                "",
                "## Purpose and Boundaries",
                "",
                f"- Skill: `{plugin_name}/{skill_name}`",
                "- Runtime source: `SKILL.md`",
                "- Purpose: `<what this skill should be discovered and used for>`",
                "- Boundary: `<what nearby work this skill must not own>`",
                "",
                "## Change Impact Map",
                "",
                "| Material change | Update here | Update in the runtime surface | Validate |",
                "| --- | --- | --- | --- |",
                "| Discovery, description, or public routing | Discovery Contract | `SKILL.md`, manifest/default prompt, README, or prompt library when applicable | Discovery and adjacent-negative prompts |",
                "| Behavior, safety boundary, tools, scripts, or runtime support | Evaluation Plan | Exact runtime files and provenance when applicable | Targeted scenario plus repository validation |",
                "| External or prior-internal source basis | Provenance | Compact source/adaptation notes and retained evidence | Provenance drift report |",
                "",
                "## Discovery Contract",
                "",
                "### Trigger Prompts",
                "",
                "| Type | Prompt | Expected routing | Runtime proof |",
                "| --- | --- | --- | --- |",
                "| Direct positive | `<user names this skill/plugin>` | Load this skill | `SKILL.md`, `agents/openai.yaml`, or plugin default prompt |",
                "| Natural positive | `<user describes the task without exact skill name>` | Load this skill | `SKILL.md` description and opening workflow |",
                "| Implicit positive | `<domain/tool/file/failure-mode prompt>` | Load this skill | Reference or script that handles the case |",
                "| Adjacent negative | `<similar task for another skill>` | Route elsewhere or stay direct | Adjacent skill named here |",
                "| Over-trigger check | `<broad or ambiguous prompt>` | Ask for scope or avoid this skill | Reason recorded here |",
                "",
                "### Surface Alignment",
                "",
                "- [ ] `SKILL.md` `name` matches folder.",
                "- [ ] `SKILL.md` `description` is single-line and trigger-rich.",
                "- [ ] Opening workflow matches the promised trigger.",
                "- [ ] `agents/openai.yaml` or plugin default prompt matches the same route when present.",
                "- [ ] Prompt-library links or README text are updated when public routing changes.",
                "- [ ] Adjacent negative prompt does not accidentally trigger this skill.",
                "",
                "## Evaluation Plan",
                "",
                "- Change under test: `<creation, improvement, upgrade, or evolution>`",
                "- Case file: use the configured skill evaluation directory (author 2-3 realistic prompts, expected outputs, and optional input files for material behavior; omit for a trivial wording fix).",
                "- Baseline: `<no skill for a new skill, previous-version snapshot for an improvement, or reason a comparison cannot run>`",
                "- Rollback: `<files or commit to revert if validation fails>`",
                "",
                "### Run And Review",
                "",
                "- Run each case in a clean context with the skill and an appropriate baseline; keep generated outputs outside the published skill.",
                "- Add observable assertions after inspecting the first outputs, then record PASS/FAIL with concrete evidence and review output quality.",
                "- Include direct/natural and adjacent-negative cases when discovery changes; add failure-targeted, artifact-loss, or held-out cases only when they test a real risk.",
                "- Compare pass counts and available time/token cost; do not claim statistics from one run or conflate structural validation with a behavioral eval.",
                "",
                "### Validation Results",
                "",
                "- Behavioral eval: `<case IDs, iteration, baseline, graded results, reviewer feedback, or explicit not-run reason>`",
                "- Actual validation run: `<command, cwd, exit status, one-line result>`",
                "- Validation not run: `<reason and exact command>`",
                "",
                "## Provenance",
                "",
                "No material external or prior-skill source was reused.",
                "",
                "## Review Status",
                "",
                "- Last reviewed: `<YYYY-MM-DD or commit>`",
                "- Next review: `<material change, source refresh, or no scheduled review>`",
                "- Durable evidence: keep long-lived source decisions or detailed results in the configured results directory only when this guide cannot stay concise.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(maintainer_path.relative_to(root))


def command_plugin_maintainer(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    plugin_name, _plugin_dir = resolve_plugin_dir(root, args.plugin)
    maintainer_path = authoring_path(root, plugin_name, None, "docs")
    maintainer_dir = maintainer_path.parent
    if maintainer_path.exists():
        raise SystemExit(f"plugin maintainer guide already exists: {maintainer_path}")
    if args.dry_run:
        print_plan(maintainer_path)
        return
    maintainer_dir.mkdir(parents=True, exist_ok=True)

    maintainer_path.write_text(
        "\n".join(
            [
                "---",
                "schema: plugin-maintainer/v1",
                "lifecycle: active",
                "provenance: original",
                f"reviewed: {date.today().isoformat()}",
                "---",
                "",
                "# Plugin Maintainer Guide",
                "",
                "> Maintainer-only package evidence. Do not route this file from a child `SKILL.md`.",
                "",
                "## Purpose and Package Boundary",
                "",
                f"- Plugin: `{plugin_name}`",
                "- Purpose: `<shared user outcome for this package>`",
                "- Owns: `<manifests, shared runtime, assets, hooks/MCP, and bundled-skill membership as applicable>`",
                "- Does not own: `<nearby package or product work>`",
                "",
                "## Owned Skills and Shared Runtime",
                "",
                "- Bundled skills: `<list each child skill and its distinct task boundary>`",
                "- Shared runtime: `<manifests, hooks, MCP, installers, assets, or none>`",
                "- External systems and action boundary: `<read-only, approval-gated write, or none>`",
                "",
                "## Change Contract",
                "",
                "Update this guide when a change affects package identity, manifests, marketplace visibility, shared runtime, membership, lifecycle, permissions, or more than one child skill. Keep task-specific instructions and evidence in the affected child skill's configured authoring guide.",
                "",
                "## Evaluation and Promotion",
                "",
                "- Hypothesis and baseline: `<why this package change is needed and what current behavior is compared>`",
                "- Required cases: `<affected skill paths, compatibility, approval/refusal, and no-op/rollback as applicable>`",
                "- Exact reviewed commit: `<commit>`",
                "- Decision: `<promote, revise, or reject>`",
                "",
                "## Provenance",
                "",
                "No material external or prior-package source was reused.",
                "",
                "## Lifecycle and Review",
                "",
                "- Replacement route: `<none or plugin/skill successor>`",
                "- Last reviewed: `<YYYY-MM-DD or commit>`",
                "- Next review: `<material package change, source refresh, or no scheduled review>`",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(maintainer_path.relative_to(root))


def command_check_plugin(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    plugin_name, plugin_dir = resolve_plugin_dir(root, args.plugin)
    codex_path = plugin_dir / ".codex-plugin" / "plugin.json"
    claude_path = plugin_dir / ".claude-plugin" / "plugin.json"
    require(codex_path, "missing Codex plugin manifest")
    require(claude_path, "missing Claude plugin manifest")
    try:
        codex = json.loads(codex_path.read_text(encoding="utf-8"))
        claude = json.loads(claude_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"invalid plugin manifest: {exc}") from exc
    if codex.get("name") != plugin_name or claude.get("name") != plugin_name:
        raise SystemExit("plugin manifest name must match directory")
    for field in ("version", "description", "skills"):
        if not codex.get(field) or codex.get(field) != claude.get(field):
            raise SystemExit(f"plugin manifests must share a nonempty {field}")
    interface = codex.get("interface") or {}
    prompts = interface.get("defaultPrompt") or []
    if not isinstance(prompts, list) or not all(
        isinstance(prompt, str) and prompt.strip() for prompt in prompts
    ):
        raise SystemExit("Codex plugin needs a concrete defaultPrompt list")
    require(plugin_dir / "skills", "missing plugin skills directory")
    maintainer = authoring_path(root, plugin_name, None, "docs")
    require(maintainer, "missing plugin maintainer guide")
    parts = maintainer.read_text(encoding="utf-8").split("---", 2)
    if len(parts) < 3 or parts[0].strip():
        raise SystemExit(f"plugin maintainer guide has invalid frontmatter: {maintainer}")
    frontmatter = parts[1]
    for field in ("schema: plugin-maintainer/v1", "lifecycle:", "provenance:", "reviewed:"):
        if field not in frontmatter:
            raise SystemExit(f"plugin maintainer guide missing frontmatter field: {field}")
    print(f"plugin OK: {plugin_name}")


def command_check_skill(args: argparse.Namespace) -> None:
    root = repo_root()
    ensure_repo(root)
    plugin_name, skill_name, skill_dir = resolve_skill_dir(root, args.skill_id)
    skill_path = skill_dir / "SKILL.md"
    require(skill_path, "missing SKILL.md")
    require(authoring_path(root, plugin_name, skill_name, "docs"), "missing skill maintainer guide")
    content = skill_path.read_text(encoding="utf-8")
    frontmatter = content.split("---", 2)
    if len(frontmatter) < 3 or frontmatter[0].strip():
        raise SystemExit("SKILL.md needs YAML frontmatter")
    if not re.search(rf"(?m)^name:\s*['\"]?{re.escape(skill_name)}['\"]?\s*$", frontmatter[1]):
        raise SystemExit("SKILL.md name must match directory")
    if not re.search(r"(?m)^description:\s*\S", frontmatter[1]):
        raise SystemExit("SKILL.md needs a description")
    if args.ready:
        for path in skill_dir.rglob("*.md"):
            if path.is_symlink():
                raise SystemExit(
                    f"cannot check symlinked scaffold file: {path.relative_to(skill_dir)}"
                )
            if path.is_file() and "TODO(skillkit)" in path.read_text(encoding="utf-8"):
                raise SystemExit(f"unfinished scaffold marker: {path.relative_to(skill_dir)}")
    report = check_skill_links.check(skill_dir)
    if report["errors"]:
        first = report["findings"][0]
        raise SystemExit(
            f"skill link check failed ({report['errors']} broken): {first['file']}: {first['link']} - {first['problem']}"
        )
    print(f"skill OK: {plugin_name}/{skill_name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check-repo")
    check.set_defaults(func=command_check_repo)

    plugin = sub.add_parser("plugin")
    plugin.add_argument("name")
    plugin.add_argument("--description", required=True)
    plugin.add_argument("--display-name")
    plugin.add_argument("--short-description")
    plugin.add_argument("--category", default="Developer Tools")
    plugin.add_argument(
        "--default-prompt", required=True, help="Concrete user action offered by the plugin"
    )
    plugin.add_argument(
        "--capability",
        action="append",
        choices=("Read", "Write"),
        help="Actual package capability; repeat as needed (default: Read)",
    )
    plugin.add_argument("--dry-run", action="store_true")
    plugin.set_defaults(func=command_plugin)

    skill = sub.add_parser("skill")
    skill.add_argument("plugin")
    skill.add_argument("name")
    skill.add_argument("--description", required=True)
    skill.add_argument("--type", choices=("workflow", "tool", "knowledge"))
    skill.add_argument("--knowledge", action="store_true", help="Add a routed domain guide starter")
    skill.add_argument(
        "--support",
        action="append",
        choices=("knowledge", "tool", "verification"),
        help="Add a selected supporting authoring prompt; may be repeated",
    )
    skill.add_argument("--dry-run", action="store_true")
    skill.set_defaults(func=command_skill)

    extraction = sub.add_parser("extraction-matrix")
    extraction.add_argument("skill_id", help="<plugin-name>/<skill-name>")
    extraction.add_argument("--filename", default="source-extraction.md")
    extraction.add_argument("--force", action="store_true")
    extraction.add_argument("--dry-run", action="store_true")
    extraction.set_defaults(func=command_extraction_matrix)

    contract = sub.add_parser(
        "contract",
        help="Write a contract skeleton in the configured location for an existing skill",
    )
    contract.add_argument("skill_id", help="<plugin-name>/<skill-name>")
    contract.add_argument("--dry-run", action="store_true")
    contract.set_defaults(func=command_contract)

    plugin_maintainer = sub.add_parser("plugin-maintainer")
    plugin_maintainer.add_argument("plugin")
    plugin_maintainer.add_argument("--dry-run", action="store_true")
    plugin_maintainer.set_defaults(func=command_plugin_maintainer)

    skill_maintainer = sub.add_parser("skill-maintainer")
    skill_maintainer.add_argument("skill_id", help="<plugin-name>/<skill-name>")
    skill_maintainer.add_argument("--dry-run", action="store_true")
    skill_maintainer.set_defaults(func=command_skill_maintainer)

    check_plugin = sub.add_parser("check-plugin")
    check_plugin.add_argument("plugin")
    check_plugin.set_defaults(func=command_check_plugin)

    check_skill = sub.add_parser("check-skill")
    check_skill.add_argument("skill_id", help="<plugin-name>/<skill-name>")
    check_skill.add_argument(
        "--ready", action="store_true", help="Also reject unfinished scaffold markers"
    )
    check_skill.set_defaults(func=command_check_skill)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
