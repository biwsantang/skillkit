"""The rule registry: every rule `skill-quality` can report, with its metadata.

The registry describes the rules. It does not run them: the rule modules still do that, and
each reports under one of the ids defined in `ids.py`. A test checks the two stay in step, so
a rule cannot exist without a registry entry. The generated rules table in the validator
README comes from here.

Prose rules are not written out again. They are read from the style files under
`skillkit/data/styles`, so the registry cannot drift from them.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from .. import prose
from . import ids

SEVERITIES = (
    "error",
    "warn",
    "info",
    "off",
)  # `off` is the default of a rule that needs an external program
SCOPES = ("repo", "plugin", "skill")
CHECKS = ("specification", "writing", "prose", "cross_skill")
PROSE_LEVELS = {"error": "error", "warning": "warn", "suggestion": "info"}


@dataclass(frozen=True)
class Rule:
    """One reportable rule."""

    id: str
    check: str
    severity: str
    summary: str
    policy: str | None = None  # the policy setting that turns it on, when it is not always on
    fixable: bool = False
    requires: str | None = None  # an external program that implements the rule
    setup: bool = False  # a finding means the check could not run, not that the content is wrong
    scope: str = (
        "skill"  # the widest part of the repository the rule looks at: repo, plugin or skill
    )


def _spec(
    rule_id: str,
    summary: str,
    *,
    policy: str | None = None,
    setup: bool = False,
    scope: str = "skill",
) -> Rule:
    return Rule(rule_id, "specification", "error", summary, policy=policy, setup=setup, scope=scope)


MAINTAINER = "require-maintainer-guides"

_BUILT_IN = (
    # Setup problems: the check could not start or finish.
    _spec(ids.POLICY, "The policy file cannot be read, or is not valid.", setup=True, scope="repo"),
    _spec(
        ids.PLUGIN_DIRECTORY,
        "The plugin directory is missing or its name is not valid.",
        setup=True,
        scope="repo",
    ),
    _spec(ids.TARGET, "The target is not a tracked plugin or skill.", setup=True, scope="repo"),
    _spec(
        ids.CATALOG_JSON,
        "A marketplace catalogue cannot be read as JSON.",
        setup=True,
        scope="repo",
    ),
    _spec(
        ids.GIT_INVENTORY,
        "The tracked plugins cannot be listed from git.",
        setup=True,
        scope="repo",
    ),
    _spec(
        ids.PROMPT_CATALOG,
        "An Agent Prompt coverage entry cannot be read.",
        policy="require-prompt-coverage",
        scope="repo",
    ),
    _spec(
        ids.PROMPT_COVERAGE,
        "Each skill needs two distinct Agent Prompt references.",
        policy="require-prompt-coverage",
    ),
    _spec(ids.DEPENDENCY, "A program the check depends on is missing.", setup=True, scope="repo"),
    # Repository and manifests.
    _spec(
        ids.ROOT_SKILLS,
        "A `skills/` directory at the repository root is not supported.",
        scope="repo",
    ),
    _spec(ids.MANIFEST_JSON, "A plugin manifest cannot be read as JSON.", scope="plugin"),
    _spec(ids.MANIFEST_OBJECT, "A plugin manifest must be a JSON object.", scope="plugin"),
    _spec(ids.MANIFEST_NAME, "The manifest name must match the plugin folder.", scope="plugin"),
    _spec(
        ids.MANIFEST_VERSION,
        "The manifest version must be strict semantic versioning.",
        scope="plugin",
    ),
    _spec(ids.MANIFEST_SKILLS, "The manifest `skills` path must be `./skills/`.", scope="plugin"),
    _spec(
        ids.MANIFEST_VERSION_PARITY,
        "The Codex and Claude manifests must declare the same version.",
        scope="plugin",
    ),
    Rule(
        ids.MANIFEST_IDENTITY_DRIFT,
        "specification",
        "warn",
        "Shared plugin identity fields differ across host manifests.",
        scope="plugin",
    ),
    _spec(
        ids.CATALOG_ENTRY,
        "A plugin needs exactly one entry in each marketplace catalogue.",
        scope="repo",
    ),
    _spec(ids.CATALOG_PATH, "A catalogue entry must point at the plugin folder.", scope="repo"),
    _spec(
        ids.CATALOG_INVENTORY,
        "The plugins a catalogue lists must match the plugins on disk.",
        scope="repo",
    ),
    Rule(
        ids.CATALOG_IDENTITY_DRIFT,
        "specification",
        "warn",
        "A catalogue identity field differs from its host manifest.",
        scope="plugin",
    ),
    _spec(ids.PLUGIN_SKILLS, "A plugin must have a `skills/` directory.", scope="plugin"),
    Rule(
        ids.MANIFEST_SCHEMA,
        "specification",
        "warn",
        "A plugin manifest does not match its JSON Schema (field types and shapes).",
        scope="plugin",
    ),
    Rule(
        ids.CATALOG_SCHEMA,
        "specification",
        "warn",
        "A marketplace catalogue does not match its JSON Schema (plugin entries, sources).",
        scope="repo",
    ),
    # Skills.
    _spec(ids.DUPLICATE_SKILL, "Two skills share a name.", scope="repo"),
    _spec(
        ids.SPEC, "The skill breaks the Agent Skills specification (frontmatter, fields, limits)."
    ),
    _spec(ids.SKILL_NAME, "The `name` in SKILL.md must match its folder."),
    Rule(
        ids.ALLOWED_TOOLS,
        "specification",
        "warn",
        "Review experimental `allowed-tools` grants; use them only when justified.",
    ),
    _spec(
        ids.SKILL_TAXONOMY,
        "The skill name is not lowercase hyphenated words within the length limit.",
    ),
    _spec(
        ids.SKILL_ACTION_NAME,
        "The skill name must start or end with an allowed action word.",
        policy="enforce-action-names",
    ),
    _spec(ids.SKILL_NAMESPACE, "A skill must not repeat its plugin name."),
    Rule(
        ids.SIZE,
        "writing",
        "warn",
        "The skill metadata or body is large (UTF-8 bytes divided by 4, not a tokenizer).",
    ),
    Rule(
        ids.SIZE_READ, "writing", "warn", "The skill metadata cannot be read for the size estimate."
    ),
    Rule(
        ids.BODY_LINES,
        "writing",
        "warn",
        "The skill instruction body exceeds its physical-line budget.",
    ),
    Rule(ids.CODE_BLOCK_LINES, "writing", "warn", "A fenced code block exceeds its line budget."),
    Rule(
        ids.BIDI_CONTROL,
        "specification",
        "warn",
        "A runtime Markdown file contains a bidirectional text control character.",
    ),
    Rule(
        ids.SOURCE_BOM,
        "writing",
        "off",
        "A runtime Markdown file starts with a UTF-8 byte-order mark.",
    ),
    Rule(ids.SOURCE_NULL_BYTE, "writing", "off", "A runtime Markdown file contains a null byte."),
    Rule(
        ids.MIXED_LINE_ENDINGS,
        "writing",
        "off",
        "A runtime Markdown file mixes CRLF and LF line endings.",
    ),
    Rule(
        ids.EXAMPLE_PYTHON_SYNTAX,
        "writing",
        "off",
        "An explicitly valid Python example does not parse.",
    ),
    Rule(
        ids.EXAMPLE_JSON_SYNTAX,
        "writing",
        "off",
        "An explicitly valid JSON example does not parse.",
    ),
    Rule(ids.LIST_DEPTH, "writing", "off", "A Markdown list exceeds the configured nesting depth."),
    Rule(
        ids.DUPLICATE_PARAGRAPH,
        "writing",
        "off",
        "An identical Markdown paragraph appears more than once.",
    ),
    Rule(
        ids.REFERENCE_DEPTH,
        "writing",
        "off",
        "A Markdown reference chain exceeds the configured depth.",
    ),
    Rule(
        ids.CROSS_SKILL_DUPLICATE_BLOCK,
        "cross_skill",
        "off",
        "An exact paragraph appears in multiple skill entry points.",
    ),
    Rule(
        ids.DUPLICATE_DESCRIPTION,
        "cross_skill",
        "off",
        "An exact description appears in multiple skill entry points.",
    ),
    Rule(
        ids.DUPLICATE_CODE_BLOCK,
        "writing",
        "off",
        "An identical fenced code block appears more than once.",
    ),
    Rule(ids.PARAGRAPH_WORDS, "writing", "off", "A prose unit exceeds the configured word budget."),
    Rule(
        ids.OUTPUT_CONTRACT,
        "specification",
        "off",
        "An optional skill output contract has invalid declarations or resources.",
    ),
    # Provenance and maintainer material.
    _spec(ids.PROVENANCE_GUIDE, "The skill has no maintainer guide.", policy=MAINTAINER),
    _spec(
        ids.PROVENANCE_VALUE, "The guide declares an invalid provenance value.", policy=MAINTAINER
    ),
    _spec(ids.PROVENANCE_REVIEWED, "The guide has an invalid review date.", policy=MAINTAINER),
    _spec(
        ids.PROVENANCE_SECTION, "The guide needs exactly one Provenance section.", policy=MAINTAINER
    ),
    _spec(
        ids.PROVENANCE_ORIGINAL,
        "An original skill must say so in its Provenance section.",
        policy=MAINTAINER,
    ),
    _spec(ids.PROVENANCE_SOURCES, "A source-backed skill must pin its sources.", policy=MAINTAINER),
    _spec(
        ids.PROVENANCE_ADAPTATION,
        "A source-backed skill needs an Adaptation section.",
        policy=MAINTAINER,
    ),
    _spec(
        ids.MAINTAINER_HIDDEN,
        "A hidden maintainer directory must move to `maintainer/`.",
        policy=MAINTAINER,
    ),
    _spec(
        ids.MAINTAINER_LEGACY, "A legacy maintainer artifact is still present.", policy=MAINTAINER
    ),
    _spec(
        ids.MAINTAINER_RUNTIME_LINK, "SKILL.md links to a maintainer artifact.", policy=MAINTAINER
    ),
    _spec(ids.MAINTAINER_EVALS, "Evals must live under `maintainer/`.", policy=MAINTAINER),
    _spec(ids.MAINTAINER_GUIDE, "The maintainer guide is missing or empty.", policy=MAINTAINER),
    _spec(
        ids.MAINTAINER_HEADINGS,
        "The maintainer guide is missing required sections.",
        policy=MAINTAINER,
    ),
    _spec(
        ids.MAINTAINER_ORPHAN,
        "Maintainer material has no corresponding plugin or skill.",
        policy=MAINTAINER,
        scope="repo",
    ),
    # Boundaries, references and hooks.
    _spec(ids.RUNTIME_BOUNDARY, "SKILL.md links outside its own skill directory."),
    Rule(
        ids.RUNTIME_BOUNDARY_LEGACY,
        "specification",
        "warn",
        "A skill on the legacy list links outside its directory.",
    ),
    _spec(
        ids.REFERENCE_SCAN_BOUNDARY,
        "A reference scan path escapes the repository or cannot be resolved.",
        scope="repo",
    ),
    _spec(ids.RETIRED_ID, "A file still names a retired skill id.", scope="repo"),
    _spec(ids.RETIRED_ROUTE, "A file still uses a retired route.", scope="repo"),
    _spec(
        ids.HOOKS, "The Python hook validator failed.", policy="validate-python-hooks", scope="repo"
    ),
    # Managed validation engines run offline by default; online links are opt-in.
    Rule(
        ids.MARKDOWNLINT,
        "writing",
        "warn",
        "Markdown hygiene findings from a limited managed PyMarkdown rule profile.",
    ),
    Rule(
        ids.EXTERNAL_LINKS,
        "specification",
        "off",
        "An HTTP or HTTPS link returned a confirmed missing response (online check).",
    ),
    Rule(
        ids.EXTERNAL_LINKS_UNAVAILABLE,
        "specification",
        "warn",
        "An online URL could not be checked; it is not confirmed broken.",
    ),
    Rule(
        ids.AGNIX,
        "specification",
        "warn",
        "Agent configuration and host compatibility findings from agnix.",
    ),
    # Composition.
    Rule(
        ids.COMPOSITION_OVERLAP,
        "cross_skill",
        "warn",
        "Two skill descriptions share most of their distinctive words.",
        policy="composition-checks",
        scope="plugin",
    ),
    Rule(
        ids.COMPOSITION_DRIFT,
        "cross_skill",
        "warn",
        "Copies of one reference file in a plugin have drifted apart.",
        policy="composition-checks",
        scope="plugin",
    ),
    Rule(
        ids.COMPOSITION_HANDOFF,
        "cross_skill",
        "warn",
        "A handoff names a skill that does not exist, or nearly matches one.",
        policy="composition-checks",
        scope="plugin",
    ),
    Rule(
        ids.COMPOSITION_COVERAGE,
        "cross_skill",
        "warn",
        "A declared workflow has no eval case of a kind it needs.",
        policy="composition-checks",
        scope="plugin",
    ),
    Rule(
        ids.COMPOSITION_SCHEMA,
        "cross_skill",
        "warn",
        "The plugin composition file does not match its JSON Schema (key names, types, limits).",
        policy="composition-checks",
        scope="plugin",
    ),
    Rule(
        ids.COMPOSITION_CONTRACT,
        "cross_skill",
        "error",
        "The plugin composition file is invalid.",
        policy="composition-checks",
        scope="plugin",
    ),
)


def prose_rules() -> tuple[Rule, ...]:
    """The prose rules, read from the built-in style files."""
    found = []
    for path in sorted(prose.BUILTIN_STYLES.glob("*/*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        severity = PROSE_LEVELS[data.get("level", "warning")]
        summary = str(data["message"]).replace("%d", "N").replace("%s", "…")
        found.append(Rule(f"{path.parent.name}.{path.stem}", "prose", severity, summary))
    return tuple(found)


def all_rules() -> tuple[Rule, ...]:
    return (*_BUILT_IN, *prose_rules())


def by_id() -> dict[str, Rule]:
    return {rule.id: rule for rule in all_rules()}
