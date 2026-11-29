# Skill source-quality rules

Skillkit checks observed source patterns. These findings do not prove instruction quality, security, or agent behavior, and Skillkit does not rewrite an instruction's meaning.

`allowed-tools` is an experimental Agent Skills field. Skillkit warns when it
is present because tool pre-approvals should be uncommon, justified, and narrow;
review the actual host semantics and permissions. Repositories may promote the
`allowed-tools` rule to `error` or turn it off through the severity policy.
The warning does not claim that the field is invalid.

## Source and structure

| Rule | Default | Scope | Behavior |
| --- | --- | --- | --- |
| `body-lines` | warn | `SKILL.md` | Warn when instruction body physical lines exceed the configured budget, default 500. |
| `code-block-lines` | warn | `SKILL.md` | Warn when a fenced block exceeds the configured budget, default 50. This measures size only; examples are not executed. |
| `bidi-control` | warn | Runtime `SKILL.md` and reference Markdown | Locate Unicode bidirectional embedding, override, and isolate controls. This is a narrow source-integrity signal, not a complete Unicode or security scan. It does not flag normal multilingual text or joiners. |
| `source-bom` | off | Runtime `SKILL.md` and reference Markdown | Report a leading UTF-8 byte-order mark. |
| `source-null-byte` | off | Runtime `SKILL.md` and reference Markdown | Report the first null byte, including inside examples. |
| `mixed-line-endings` | off | Runtime `SKILL.md` and reference Markdown | Report files containing both CRLF and LF line endings; consistent CRLF is accepted. |
| `list-depth` | off | `SKILL.md` | Report Markdown list nesting beyond the configured depth, default 3. |
| `duplicate-paragraph` | off | `SKILL.md` | Report exact paragraph text repeated after whitespace normalization. Intentional repetition may be useful. |
| `duplicate-code-block` | off | `SKILL.md` | Report repeated fenced blocks of at least three lines with identical content and language. |
| `paragraph-words` | off | `SKILL.md` | Report prose units over the word budget, default 120; inline and fenced code are excluded. Lists and table cells are separate units. |
| `reference-depth` | off | `SKILL.md` and reachable Markdown | Report files whose shortest local reference path from `SKILL.md` exceeds the budget, default one hop. Cycles terminate; this does not measure the longest possible route. |
| `cross-skill-duplicate-block` | off | Skill entry points | Report paragraphs of at least 20 words repeated across skills after whitespace normalization; code fences are excluded. |
| `duplicate-description` | off | Skill descriptions | Report descriptions that match exactly after whitespace normalization. |
| `example-python-syntax` | off | `SKILL.md` | Parse Python fenced examples explicitly labeled `example=valid`; never execute them. |
| `example-json-syntax` | off | `SKILL.md` | Parse JSON fenced examples explicitly labeled `example=valid`; never execute them. |

Example configuration in `.skillkit.json`:

```json
{
  "lint": {
    "extends": "default",
    "max-body-lines": 500,
    "max-code-block-lines": 50,
    "max-list-depth": 3,
    "max-paragraph-words": 120,
    "max-reference-depth": 1,
    "duplicate-block-min-words": 20,
    "duplicate-scope": "plugin",
    "rules": {
      "example-*-syntax": "warn",
      "list-depth": "warn"
    }
  }
}
```

Limits must be positive integers. Rule severity and per-path overrides use the existing policy resolver; `--rule 'example-*-syntax=warn'` enables both example checks for one invocation. Unannotated, `example=invalid`, and `example=fragment` blocks are not syntax-checked. The annotation is a Skillkit convention, not an Agent Skills requirement. Existing `size` estimates remain UTF-8 bytes divided by four and are not tokenizer measurements.

Duplicate block and description checks compare siblings within a plugin by default. Set `duplicate-scope` to `marketplace` to compare all discovered skills, including uncatalogued or legacy directories. A targeted check may inspect other skills within the chosen comparison scope, but reports findings on the selected target. Duplicate results are review signals, not recommendations to delete shared safety instructions.

For example, opt into the depth and exact-block checks for one plugin:

```sh
skillkit check --target plugins/brainkit --scope target \
  --rule reference-depth=warn --rule cross-skill-duplicate-block=warn
```

Reference traversal stays inside the skill unless `allow-plugin-references` is enabled. It skips external URLs, missing paths, and paths outside the permitted boundary; the separate link and boundary checks own those diagnostics. An unreadable or non-UTF-8 file required by an enabled analysis produces a setup error rather than a clean result.

## Wording

The built-in prose linter already covers description length through the specification validator, description person/trigger patterns, placeholders, adjacent repeated words, hedging, wordiness, filler, and sentence length. The additional `Skill.ModalStacking`, `Skill.UnboundedQuality`, and `Skill.Pleasantry` rules are suggestions. They identify configured text patterns; they do not weaken mandatory requirements or automatically rewrite text. Fenced and inline code are excluded by the existing prose engine. Quoted prose is still analyzed, so examples in blockquotes can produce findings.

For preferred terminology, add a repository-specific substitution rule, for example `styles/Team/Terminology.json`:

```json
{
  "extends": "substitution",
  "level": "warning",
  "scope": "text",
  "message": "Consider '%s' instead of '%s'.",
  "swap": { "working tree": "worktree" }
}
```

Select it in `.skillkit.json`: `{ "prose": { "styles": ["Skill", "Team"], "styles-path": ["styles"] } }`. This keeps organizational vocabulary out of the universal default.

## Managed checks

| Rule | Scope | Default | Needs | Description |
| --- | --- | --- | --- | --- |
| `external-links` | skill | off | — | Opt-in online link checking. |
| `markdownlint` | skill | warn | — | Managed Markdown hygiene. |

The proposed profile system, tokenizers, semantic overlap/contradiction judgments, and general language-specific scanning of arbitrary code samples are not implemented by these rules.
