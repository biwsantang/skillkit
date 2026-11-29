# Marketplace Repository Conventions

Default conventions for a Codex and Claude plugin marketplace. A repository can
override any of them in its own `AGENTS.md`, `CONTRIBUTING` guide or
`.skillkit.json`; the repository wins over this reference.

## Load Only the Relevant Sections

| Work | Read |
| --- | --- |
| Any skill change | Scope, Skill Shape, Maintainer Artifacts, Reference Organization, and Validation |
| New or changed plugin | Plugin Shape and Plugin Design |
| Hook behavior | Hook Shape and Validation |
| Choosing a skill name | Skill Naming Taxonomy and Semantic Short Names |
| Generating starter files | Scaffolding Helper after the target behavior is understood |

This is a detailed convention reference. The task guides at the root of
`references/` choose when to read it; do not treat this file as the default
reading list for every task.

## Scope

Work only in the marketplace repository that owns the plugin. If the current directory is not that repository, ask which repository owns it and use its existing checkout or feature worktree.

Do not create or edit user-local skill/plugin directories. This marketplace publishes repo-bundled plugins, not personal one-off skills.

## Plugin Shape

Each plugin directory must contain:

```text
plugins/<plugin-name>/
├── .codex-plugin/plugin.json
├── .claude-plugin/plugin.json
├── assets/<logo>.svg
└── skills/
```

Use lowercase kebab-case plugin names. If the repository uses an organisation prefix (see `plugin-namespace-prefix` in its validation policy), apply it to owned workflow bundles unless a brand is intentionally different.

Plugin names are namespaces. Skill names are runtime entrypoints. Keep
organisation ownership in the plugin name by default, and keep the organisation
name inside a skill name only when it names the specific asset, brand, domain,
or output identity, such as `brand-reference` or `create-pptx`.

Codex manifests include UI metadata in `interface`. Claude manifests stay minimal. Both manifests must set `"skills": "./skills/"`.

Add every plugin to both marketplace catalogs:

- `.agents/plugins/marketplace.json`
- `.claude-plugin/marketplace.json`

Also update the plugin table in `README.md`.

### Plugin Maintainer Artifact

Every published plugin has a package-level maintainer guide at
`authoring/docs/<plugin>/index.md` in the separate layout. It records shared package ownership, bundled
skill membership, manifests and shared runtime, lifecycle, provenance, and
package-level evaluation. It does not repeat child skill instructions.

Use only this compact frontmatter:

```yaml
---
schema: plugin-maintainer/v1
lifecycle: active
provenance: original
reviewed: YYYY-MM-DD
---
```

Keep task-specific boundaries, evidence, and runtime behavior in each child
skill's own `authoring/docs/<plugin>/<skill>.md` and `SKILL.md`.

## Plugin Design

Decide what kind of plugin is being created before scaffolding. A valid plugin
folder is not enough; the plugin needs a coherent runtime surface.

- **Plain plugin bundle:** one or more related skills with no ambient runtime.
  Keep manifests, logo, marketplace entries, README row, skill folders, and
  maintainer provenance aligned.
- **Router plugin bundle:** several skills serve one workflow family. Make the
  Codex `defaultPrompt`, display metadata, README wording, and skill
  descriptions agree on routing. Check duplicate skill names across plugins.
- **Hook-bearing context plugin:** hooks inject short advisory context. Document
  why each event is needed, keep false positives quiet, and keep hook output
  compact.
- **Stateful hook plugin:** hooks write session or project state. Document state
  paths, opt-out config, redaction/privacy behavior, atomic writes, and recovery
  behavior.
- **Command/tool hook plugin:** hooks react to tool payloads or command output.
  Keep matcher scope narrow, parse payloads defensively, and avoid target-repo
  mutation or external calls unless explicitly documented and approved.
- **Security-sensitive runtime plugin:** hooks, MCP servers, installers, broad
  permissions, external execution, or credential-adjacent behavior. Run
  `review-security` before publishing and do static inspection before
  any runtime execution.

Plugin manifests should be user-facing but not inflated. Codex
`interface.defaultPrompt` should be a concrete starting action, not a marketing
sentence. Claude manifests should stay minimal unless the runtime needs a field.

## Hook Shape

The following Python shape is this marketplace's portable convention, not a
universal Codex or Claude requirement. Confirm event, matcher, handler, trust,
and registration against each targeted runtime. A static scan or direct fixture
run cannot prove that a host actually loads and executes the hook.

Hooks live under:

```text
plugins/<plugin-name>/hooks/
├── hooks.json
└── <hook-helper>.py
```

Use hooks only when ambient context is materially better than an explicit skill
step. Heavy scanning, repair, external calls, installs, or broad repo mutation
belong in explicit skill scripts, not inline hook execution.

Every hook command must support both Codex and Claude plugin roots:

```sh
sh -c 'plugin_root="$PLUGIN_ROOT"; if [ -z "$plugin_root" ]; then plugin_root="$CLAUDE_PLUGIN_ROOT"; fi; [ -n "$plugin_root" ] || exit 0; exec python3 "$plugin_root/hooks/<helper>.py"'
```

Hook requirements:

- Set a short timeout, normally `5`.
- Use local deterministic inspection by default.
- Exit successfully and silently when the event or prompt is irrelevant.
- Parse hook payload JSON defensively; tolerate missing or unknown fields.
- Keep output short, operational, and free of secrets.
- Fit every complete action and approval instruction inside the emitted context
  budget. Put required decisions first; never rely on slicing a longer message
  to the limit, because that can silently remove its final instruction.
- Keep `PostToolUse` handling in a dedicated branch so ordinary tool calls stay
  quiet. Match the command and its result separately; a quoted error in a
  source listing is not a live command failure. Check each target runtime's
  success and failure hook events before relying on a tool failure signal.
- For state writes, use atomic temp-file replacement and add a concurrency
  smoke test.
- For compact/session hooks, preserve useful context without copying raw
  transcripts unless the plugin explicitly documents that mode and privacy
  boundary.
- For production, credential, or external-side-effect hooks, stop at advisory
  context unless the user has explicitly approved the runtime action.

## Skill Shape

Each skill lives at:

```text
plugins/<plugin-name>/skills/<skill-name>/SKILL.md
```

Rules:

- `name:` must match the skill folder name.
- `description:` must be a single-line trigger description.
- Keep names under 64 characters.
- Keep descriptions under 1024 characters.
- Keep always-read instructions in `SKILL.md`: core workflow, safety
  invariants, mandatory output/verification criteria, and one short standard
  template/checklist used on every invocation. Compact means readable, not
  minimized by default.
- For domain workflows, write those always-read instructions as a guidebook.
  Explain the outcome and boundary, and the important relationships. For each
  material controlled field or decision, say what it means, how its valid value
  is chosen, who owns that choice, and what to do when it is unknown. End with
  the path through verification. A raw field ID, observed enum values, or
  “query metadata” is not enough to teach a person or agent how to operate the
  workflow.
- Classify information as stable identity, project-durable context, or dynamic
  state. When every invocation needs a company squad/team catalogue, approved
  aliases, service/repository identity, role list, or controlled vocabulary,
  include the complete known catalogue in that skill's runtime surface. Do not
  reduce it to a few examples or hide it in maintainer evidence. Validate a
  canonical entry live before a write; surface a project/catalogue mismatch.
- Put detailed but optional behavior in `references/` **inside that same skill**
  and link it directly from `SKILL.md` with a descendant path such as
  `references/<topic>.md`. The boundary is defined once, in
  [`../../skill-design/generated-skill-output-rules.md`](../../skill-design/generated-skill-output-rules.md).
- Use `scripts/` for deterministic or repeated file/JSON operations.
- Avoid extra README, changelog, installation, or process files inside a skill.

## Maintainer Artifacts

Keep contributor-only evidence outside the distributable plugin. In the separate
layout, use the configured docs, specs, evals, results and tests folders, for
example `authoring/docs/<plugin>/<skill>.md` and
`authoring/evals/<plugin>/<skill>/`. In inline repositories, resolve their
existing configured layout instead. Runtime files stay inside the skill.

Every published skill has `authoring/docs/<plugin>/<skill>.md`. It contains the fixed
**Purpose and Boundaries**, **Change Impact Map**, **Discovery Contract**,
**Evaluation Plan**, **Provenance**, and **Review Status** sections, plus the
compact `provenance:` and `reviewed:` frontmatter fields. Do not link
repository authoring material from the target `SKILL.md`; Skillkit loads it while
authoring, reviewing, or improving the target. Tiny prose-only fixes may omit
an artifact update when they do not change routing, behavior, or provenance.
Use `authoring/results/<plugin>/<skill>/` only for durable supporting detail that would
make the main guide hard to scan.

## Reference Organization

Put a template in `SKILL.md` when there is one short standard form that every
invocation needs. Put templates in local `references/` only when they are
selective, have multiple variants, are reusable as standalone artifacts, or are
large/complex enough to hide the main workflow. A small skill may need no
runtime references at all.

Keep a short field/decision guide in `SKILL.md` whenever it is required on every
invocation. Move it to a same-skill reference only when it has selective
branches, multiple variants, or becomes large enough to obscure the operating
flow. Keep raw implementation identifiers and stale option snapshots in
maintainer evidence unless execution actually needs them.

Default to flat support files for small skills:

```text
references/<topic>.md
```

Use nested reference folders only when the skill has many support files or clear
domains that benefit from selective loading. Nested references must include a
task guide or folder `README.md` that explains when to load each file.

Rules:

- Keep `SKILL.md` routes exact: name the specific file or index to read.
- Keep every runtime route self-contained under its owning
  `plugins/<plugin>/skills/<skill>/` directory. If two skills need the same
  runtime rule, adapt it locally in both; use repository authoring material and provenance to
  record common sources and synchronize future changes.
- Do not ask agents to read an entire folder vaguely.
- Use numbered prefixes only when files have a required read order.
- Keep one-time implementation reports and PR review notes out of runtime
  references. Keep durable discovery, impact, and evaluation guidance in
  `authoring/docs/<plugin>/<skill>.md`; use PR notes for one-time evidence.
- Do not nest references just to look organized; a flat folder is better when
  there are only a few durable references.

## Skill Naming Taxonomy

Use grammar to signal what a skill does. Do not add mechanical prefixes such as
`tool-`, `workflow-`, or `ref-`, and do not repeat the plugin namespace inside
the skill name unless it is semantically part of the artifact.

| Skill kind | Naming pattern | Examples |
| --- | --- | --- |
| Workflow skill | `verb-object` | `review-pr`, `repo-security`, `sprint` |
| Tool/action skill | `verb-object` or `object-action` when clearer | `create-pull-request`, `login-mongosh`, `run-test` |
| Knowledge/reference/asset skill | `object-reference`, `object-guideline`, `object-schema`, or similar noun-category form | `backend-db-schema`, `brand-reference`, `employee-reference` |
| Asset-generating skill | `create-object` or `build-object` | `create-pptx`, `build-loan-calculator` |
| Object command surface | short object/domain name | `wiki`, `dreaming`, `learn-repo` |
| Type-specific lifecycle command surface | `<type>-ticket` only for a deliberately routed family | `epic-ticket`, `story-ticket`, `bug-ticket`, `subtask-ticket` |

Choose a name from observed usage, not from taxonomy alone:

1. Identify the user's request, intended outcome, domain, and actual scope.
   Compare relevant existing entry points and real user phrases when evidence
   exists; do not treat unrelated installed skills as catalog conflicts.
2. Decide whether to reuse, extend, rename, split, merge, or introduce a skill.
   Consider independent usefulness, distinct outcomes, specialized judgment,
   permissions and verification boundaries. An internal step or a new name alone
   does not justify a separate skill.
3. Propose a few concise names that an intended user would naturally say. Prefer
   action-object names for actions, but retain established terms, clear single
   verbs, and noun-based reference names where they fit. Avoid vague `manage`,
   `handle`, or `process` when a more precise word matches the whole scope;
   these words are not violations or automatic reasons to split a lifecycle.
   Do not change meaning merely to use an approved verb: synthesis can exceed
   summarization. A name that can be read narrowly needs explicit assessment
   against the full scope: if it may obscure a supported capability, suggest
   an accurate broader name alongside any defensible case for retaining it.
4. Compare the candidates with their namespace and related verb and object
   families. Keep meaningful distinctions; do not repeat the namespace solely
   for symmetry or force an unfamiliar form for autocomplete. Review whether a
   short name actually covers every advertised operation. If not, propose a
   broader accurate name or explain the trade-off; description keywords alone
   cannot make an underinclusive name clear.
5. Put useful alternative user phrases in the description and discovery cases,
   rather than creating duplicate skills. A phrase in a description is not a
   host command alias. Confirm actual host search, autocomplete or alias support
   before promising it. Test direct, natural and adjacent-negative requests
   using the [discovery audit](../discovery/discovery-audit.md).

Decision rules:

- Plugin names stay brand/domain namespaces, optionally with the organisation prefix.
- Skill names must not repeat the plugin namespace by default.
- Keep an organisation name in a skill name only when it identifies the specific
  asset, brand, domain, or output, not merely ownership.
- Prefer clear action-object names over broad nouns: `story-ticket`
  beats `jira-summary`, and `agent-security` beats
  `agent-skill-security`.
- When the plugin already supplies the domain and the skill acts as a command
  surface over that object, prefer the phrase users naturally type after `/`.
  Use precise descriptions and routing sections to carry the action detail.
- A user-requested type-specific lifecycle family may use the narrowly scoped
  `<type>-ticket` form when each command manages a distinct full ticket
  lifecycle and the plugin routes the family together. Add each approved name
  to the validator exception list with a comment; do not treat arbitrary
  `*-ticket` nouns as action-object names or a general exception.
- Reference skills should read like durable context, not commands, unless they
  generate an artifact.

### Semantic Short Names

Prefer a concise name when it preserves the skill's practical domain meaning.
Use an established engineering shorthand or the natural action form of the
domain, and expand the full term in the description so natural-language
discovery remains strong.

| Full concept | Short form | Why it is acceptable |
| --- | --- | --- |
| Infrastructure discovery | `learn-infra` | `infra` is an established engineering shorthand for infrastructure. |
| Observability and SLO review | `observe-slo` | `observe` states the read-only action performed against observability and SLO evidence. |
| Datadog dashboard management | `dd-dashboard` | `dd` is an established local/vendor shorthand when paired with the concrete resource. |

Rules:

- Keep the distinguishing domain or object: use `observe-slo`, not `observe`,
  and `learn-infra`, not `learn`.
- Expand short forms in the `description` and user-facing prompts: for example,
  name Datadog, observability, SLO, error budget, or infrastructure explicitly.
- Use a verb only when it truthfully states the skill's action. `observe-slo`
  is appropriate for a read-only review; it would not be a substitute for a
  skill that mutates Datadog objects.

## Scaffolding Helper

Use the helper after planning the skill/plugin behavior:

```bash
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py check-repo
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py plugin <plugin-name> --description "<description>" --default-prompt "<concrete starting action>" --capability Read
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py skill <plugin-name> <skill-name> --description "<description>"
# For broad source synthesis only:
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py extraction-matrix <plugin-name>/<skill-name>
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py check-plugin <plugin-name>
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py check-skill <plugin-name>/<skill-name>
python3 plugins/skillkit/skills/create-skill/scripts/check_skill_links.py plugins/<plugin-name>/skills/<skill-name>
```

`check-skill` already runs the link check; the standalone script also works on
any skill or plugin directory, without a marketplace layout.

The helper reads repository identity (developer name, repository URL, licence,
brand colour, logo, and an optional repository-name guard) from the data-only
`.skillkit.json` at the repository root; without it, output is organisation-neutral.
The helper writes starter files, including maintainer guides with `plugin`
and `skill`; replace all placeholders and validate before publishing. Its
generated `SKILL.md` also states the self-contained runtime boundary; it does
not update marketplace files, README, or decide provenance quality. Add
`--dry-run` to `plugin`, `skill`, or `extraction-matrix`
to inspect the intended paths without writing.

## Validation

Use the normal repo gate for every plugin or skill change:

```bash
skillkit check
```

Hook-bearing changes are covered by the same gate when the repository policy enables `validate-python-hooks`; otherwise also run the repository's hook validation.

For broader plugin compatibility, use `skillkit hook lint --runtime codex` and
`--runtime claude` for bounded structural inspection. Run trusted handler fixtures
with `skillkit hook test`; this executes local code and is not a sandbox. Verify
actual registration and event delivery in the selected hosts separately. Avoid
unbounded completion retries and test irrelevant input, timeout, and repeat runs.

For hook script changes, add targeted smoke commands. For stateful hooks, include
a concurrent invocation smoke that would expose shared-temp-file races.
