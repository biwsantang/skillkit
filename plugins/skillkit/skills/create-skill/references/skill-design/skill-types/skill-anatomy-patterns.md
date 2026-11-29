# Skill Anatomy Patterns

Use this reference when creating or improving the internal shape of a
skill, plugin-bundled agent, command wrapper, reference set, or deterministic
script package. It distills patterns from high-signal public skill hubs into
repository-compatible guidance.

Do not copy upstream prose. Extract behavior, rewrite it in the repository voice, and
keep the result compact through direct references and scripts.

## Use After Type Classification

Classify the top-level type with
`references/skill-design/skill-types/type-decision-matrix.md` first, then use this file for the
second-level anatomy. This prevents a valid skill folder from mixing persona,
workflow, script, and reference patterns until none of them work well.

| Anatomy | Top-level type | Use when | Required runtime shape |
| --- | --- | --- | --- |
| Workflow skill | Workflow | The agent must follow an ordered process. | Overview, process, completion criteria, verification, red flags. |
| Discipline/compliance skill | Workflow | The agent may rationalize away a quality/safety/process rule. | Core principle, non-negotiable rule, common rationalizations, pressure tests, completion criteria. |
| Stateful skill | Workflow | Work resumes across sessions or writes durable project state. | Session start protocol, state files, write protocol, resume behavior. |
| File-format/syntax skill | Tool/action | The skill creates or edits a structured format. | Workflow, schema/syntax, examples, validation, selective syntax references. |
| Deterministic tool skill | Tool/action | Scripts are the reliable execution path. | Input requirements, exact commands, output contract, verification checkpoints, failure handling. |
| Concept/vocabulary skill | Knowledge/reference/asset | Shared language changes design or review quality. | Glossary, principles, rejected framings, relationships, deeper references. |
| Agent/persona spec | Workflow | The user needs a role to spawn or invoke. | Role, mission, critical rules, workflow, output standards, linked skills. |
| Command wrapper/router | Tool/action | A short command should invoke one or more skills. | One-line invocation, task scope, output format. Do not duplicate skill bodies. |
| Plain plugin bundle | Tool/action or knowledge/reference/asset | Multiple skills/agents/scripts belong together without ambient runtime behavior. | Manifest metadata, skill routing, provenance, marketplace updates, README row, validation. |
| Router plugin bundle | Workflow | One plugin groups related skills for a workflow family. | Routing table, default prompt, aligned skill descriptions, duplicate-name check, prompt-library links when relevant. |
| Hook-bearing context plugin | Tool/action | A plugin needs lightweight ambient context injection. | Hook event rationale, cross-runtime wrapper, quiet irrelevance behavior, compact output contract, hook validation. |
| Stateful hook plugin | Tool/action | A hook writes session, wiki, repo, or project state. | State paths, privacy/redaction, opt-out config, atomic write protocol, concurrency smoke, recovery behavior. |
| Command/tool hook plugin | Tool/action | A hook reacts to tool calls, command output, or event payloads. | Matcher scope, payload parsing contract, bounded local inspection, no unapproved external side effects. |
| Security-sensitive runtime plugin | Tool/action | The plugin includes hooks, MCP, installers, broad permissions, external execution, or credential-adjacent logic. | Static inspection first, `review-security`, explicit runtime approval, least-privilege manifest and tool surface. |

If one artifact seems to need multiple anatomies, choose a primary runtime shape
and route to secondary files. Example: a code-review skill can be a workflow
skill with a deterministic script reference; it should not become an agent
persona plus script manual plus command docs in one `SKILL.md`.

## Frontmatter And Trigger Description

skills must keep `name` aligned with the folder and keep `description`
single-line, concrete, and under repo limits.

Name the skill for its runtime intent. Workflow and tool skills should usually
be action-object names (`review-pull-request`, `create-pull-request`,
`run-test`), while a plugin-scoped command surface can use compact domain
language such as `repo-security`. Reference and knowledge skills should usually be
noun-category names (`backend-db-schema`, `brand-reference`). Asset
generation skills use verbs when the skill creates a durable artifact
(`create-pptx`, `build-loan-calculator`). Keep an organisation name in a skill name only when it is
part of the asset or domain identity, not as a generic ownership prefix.
When the plugin already provides the object/domain and the skill is the command
surface over that object, choose the short phrase users would naturally type
after `/`, such as `wiki`, `dreaming`, or `learn-repo`; keep the action routing
in the description and body.

Description checklist:

- State what the skill does.
- Include high-signal user contexts, phrases, domains, file types, or tools.
- Include important negative routing only when it prevents a likely wrong trigger.
- Keep "when to use" in the description; the body loads only after triggering.
- Avoid broad nouns such as "quality", "workflow", or "best practices" without
  the concrete situations that should trigger the skill.

Default generated skill frontmatter to `name` and single-line
`description`. Add other supported fields, such as `license`, `compatibility`,
or `metadata`, when they accurately describe the skill; do not add fields only
because an upstream supports them.

Do not add `allowed-tools`. It does not reliably constrain runtime tools in
real executions, so runtime tool policy belongs to the host environment. If an
upstream uses this unsupported field, record the keep/drop decision in the
owning `authoring/docs/<plugin>/<skill>.md` instead of copying it into `SKILL.md`.

## Body Section Patterns

### Workflow Skill

Use this default for most procedural skills:

1. `Overview`: the durable outcome and why the process exists.
2. `When to Use` / `When NOT to Use`: only if the boundaries matter after the
   skill has loaded. The trigger-critical version still belongs in description.
3. `Process`: ordered steps. Each major step should end with a checkable
   completion criterion.
4. `Verification`: commands, inspections, or artifacts that prove completion.
5. `Red Flags`: signs the agent is drifting, guessing, or prematurely finishing.
6. `References`: direct pointers with when-to-read conditions.

Preserve hard source invariants. If an upstream says every framework-specific
decision needs a citation, every review must check five axes, or every plan must
include a rollback path, do not soften that to "important" or "non-obvious"
cases. If you intentionally relax a hard invariant for repository fit, state the
relaxation and reason in notes/provenance.

### Discipline Or Compliance Skill

Use when the skill is meant to stop tempting bad behavior such as skipping root
cause analysis, omitting tests, over-compressing source material, or declaring
work complete without verification.

Add:

- `Core Principle`: one sentence the agent can carry through the task.
- `Non-negotiable Rule`: the behavior that must not be skipped.
- `Common Rationalizations`: the exact excuses agents tend to use.
- `Pressure Tests`: user-style prompts that would expose the failure.
- `Completion Criteria`: observable proof the rule was followed.

Use firm language only where the cost of skipping is real. For ordinary syntax
or reference skills, pressure testing is usually unnecessary bloat.

### Stateful Skill

Use for multi-session interviews, wiki/research flows, long-lived planning, or
anything that writes durable state.

Include:

- `Session Start Protocol`: check for prior state before asking new questions.
- `State Files`: path, purpose, owner, and what is safe to overwrite.
- `Write Protocol`: where raw capture, synthesis, decisions, and open questions
  go.
- `Resume Behavior`: how to report current status and continue.

If references are fillable templates, make that explicit. A reference can be an
operating artifact, not only background reading.

### File-Format Or Syntax Skill

Use for structured files such as Markdown variants, YAML, JSON Canvas, rulesets,
schemas, manifests, slide formats, or config languages.

Include:

- what standard knowledge is assumed.
- exact schema/syntax rules that are specific to the target format.
- common edit/create workflows.
- validation commands or parser checks.
- render/open checks when the target tool is available.
- focused references for large syntax areas.

When generating validators, match the source format's strictness in both
directions:

- Do not reject source-valid sparse files unless the source says they are
  invalid.
- Do not accept values that the source schema forbids, such as non-integer
  coordinates when the source requires integers.
- Include at least one source-valid minimal fixture and one invalid fixture for
  deterministic validators.
- Compare generated validation rules against source schema tables or examples
  and record any deliberate divergence.

### Deterministic Tool Skill

Use when a script should do the reliable work and the skill should dispatch to
it.

Include:

- `How This Skill Is Organized`: names of scripts, references, fixtures.
- `Input Requirements`: accepted file types, fields, arguments, assumptions.
- `Tools`: exact commands and when to run each.
- `Output Formats`: file paths, schemas, and expected records/sections.
- `Verification Checkpoints`: what to inspect after each command before moving
  on.
- `Failure Handling`: missing input, parse failure, stale environment, partial
  output, unsupported option.
- `Regression Fixtures`: small examples if the script is fragile or important.

Do not add a script merely because it looks professional. Add one when repeated
or deterministic behavior would otherwise be reimplemented by agents.

When consolidating multiple upstream tools into one dispatcher, make the output
surface explicit:

- List each upstream mode or script and its generated command.
- Preserve each important output family or record why it was dropped, merged, or
  renamed.
- Provide a fixture or smoke command for every generated dispatcher mode, or
  state why a mode cannot be fixture-tested locally.
- Keep mode-specific output contracts visible in `SKILL.md` or a directly routed
  reference, not only in private notes.

### Concept Or Vocabulary Skill

Use when the skill's value is shared language, review criteria, or design
judgment rather than a command sequence.

Include:

- `Glossary`: exact terms and meanings.
- `Principles`: decision rules.
- `Rejected Framings`: tempting terms or mental models to avoid.
- `Relationships`: how concepts constrain each other.
- `Going Deeper`: references that expand only the needed branch.

These skills should be concise and sharp. They are not a home for broad essays.

### Agent Or Persona Spec

Use only when defining a role to spawn or invoke. Do not smuggle persona sections
into ordinary skills.

Include:

- `Role & Expertise`
- `Core Mission`
- `Critical Rules`
- `Workflow Process`
- `Output Standards`
- `Communication Style` only if it changes the deliverable
- `Skills / References` for orchestration

If the user asks for "an expert reviewer persona", create an agent spec. If the
user asks for "a review process any agent can follow", create a skill.

### Command Wrapper Or Router

A command wrapper should stay tiny:

```markdown
---
description: Conduct a five-axis code review
---

Invoke `create-skill` or `<target-skill>`.

Review <scope>. Output <format>.
```

If a command grows into process documentation, move that process into a skill and
make the command call it.

### Plugin Bundle

Use this for marketplace-level work where several skills, scripts, hooks, or
agents belong under one installable unit.

Include:

- `Plugin purpose`: the workflow family and why the plugin boundary exists.
- `Skill routing`: which skill handles which request and what should not route
  here.
- `Manifest surface`: display name, descriptions, capabilities, default prompt,
  logo, repository, and license.
- `Registration surface`: both marketplace catalogs, README row, provenance,
  prompt-library links when relevant.
- `Validation`: repo validator, provenance drift, hook validator when hooks are
  present, and task-specific smokes.

Keep plugin copy grounded in what the plugin actually does. Do not let Codex UI
metadata advertise skills that were moved elsewhere or hooks that are only
planned.

### Hook-Bearing Plugin

Use hooks only when automatic context materially improves repeated work. A hook
is part of the runtime surface, so it needs a stricter anatomy than a passive
reference.

Include:

- `Event rationale`: why `SessionStart`, `UserPromptSubmit`, `PostToolUse`,
  `PreCompact`, `PostCompact`, `Stop`, or another event is needed.
- `Matcher scope`: which events need `matcher` and how false positives stay
  quiet.
- `Command wrapper`: support both `PLUGIN_ROOT` and `CLAUDE_PLUGIN_ROOT`.
- `Payload contract`: accepted payload fields, missing-field behavior, and
  defensive parsing.
- `Output contract`: when the hook prints, how much it prints, and what it must
  never reveal.
- `Side-effect boundary`: read-only, advisory write, state write, or approved
  external action.
- `Validation`: `jq empty`, the repository's hook validation, hook helper syntax
  compile, focused fixture payloads, and concurrency smoke for state writes.

Prefer advisory hooks. Keep expensive scans, remote calls, repair logic, installs,
and broad repo mutation in explicit skill scripts.

## Reference Design

Choose a reference type deliberately:

- **Passive reference:** syntax, checklist, facts, thresholds, policy.
- **Fillable working template:** raw capture, synthesis, decisions, open
  questions, output contract.
- **Deepening reference:** advanced branch loaded only for a specific condition.
- **Dispatch/variant reference:** language, framework, provider, domain, or tool
  variants selected by the main skill.

Every reference must be discoverable from `SKILL.md` with a direct pointer:

```markdown
For tracked-change handling, read `references/redlining.md`.
For YAML schema details, read `references/schema.md`.
For pressure-testing this skill, read `references/pressure-tests.md`.
```

Avoid orphan references. If a future agent cannot tell when to load the file, it
is not progressive disclosure; it is hidden context.

## Quality Smells

Stop and revise when you see:

- persona identity sections inside a procedural skill.
- scripts without input/output contracts or verification checkpoints.
- references not mentioned from `SKILL.md`.
- "When to use" guidance only in the body, not the description.
- broad trigger nouns without concrete contexts.
- completion criteria that are not checkable.
- a large `SKILL.md` that should route to references.
- copied upstream structure that conflicts with repository conventions.
- extra frontmatter copied from an upstream without a runtime need.
- generated validators that are stricter or looser than the source format
  without saying so.
- deterministic dispatcher modes without matching fixtures or smoke checks.
- hard source invariants softened into optional guidance.
- command wrappers that duplicate complete skill bodies.
- plugin manifests, README, prompt-library, and provenance advertising different
  skill names or plugin boundaries.
- hook manifests that work only in Claude or only in Codex because they use a
  single runtime root variable.
- `PostToolUse` hooks that print on unrelated tool calls.
- state-writing hooks without atomic writes, redaction, opt-out config, or a
  concurrency smoke.
- too many hard `MUST` rules without a real failure mode.

## Lightweight Anatomy Evals

For substantial create/improve work, add or mentally run 3-5 user-style checks:

- A prompt that should trigger the skill from description alone.
- A prompt that should route to a reference file and would fail if the reference
  were orphaned.
- A prompt that would expose persona/procedure mixing.
- For tool skills, a prompt that requires exact input/output and verification.
- For discipline skills, a prompt that tempts the agent to skip the hard step.
- For file-format skills, one source-valid minimal fixture and one invalid file
  that prove validator strictness matches the source.
- For deterministic dispatcher skills, one fixture or smoke command per mode.
- For plugin bundles, a prompt that requires the right skill routing plus a
  registration check across manifests, marketplaces, README, and provenance.
- For hook-bearing plugins, a fixture payload for a relevant event and one
  irrelevant event that should produce no output.
- For stateful hooks, concurrent fixture invocations that prove temporary files
  and state writes do not collide.

These checks can live in PR notes, provenance, or a small eval reference when the
change is broad. They should exercise the preserved behavior, not merely confirm
that the folder validates.

## Source Pattern Extraction Notes

These patterns were adapted from eight public hubs inspected on 2026-06-24:

| Source | Concrete pattern adapted |
| --- | --- |
| `obra/superpowers` | Discipline skills need core principles, rationalization defenses, and pressure tests. |
| `affaan-m/ECC` | Stateful skills need resume protocols, state files, write protocols, and fillable references. |
| `mattpocock/skills` | Vocabulary skills benefit from exact terms, rejected framings, and user-invoked/reference-only boundaries. |
| `msitarzewski/agency-agents` | Agent/persona specs should be separate from procedural skills. |
| `garrytan/gstack` | Shared runtime preambles should be generated or referenced, not hand-copied into every skill. |
| `addyosmani/agent-skills` | Workflow skills work well with overview, use boundaries, process, red flags, verification, and thin command wrappers. |
| `kepano/obsidian-skills` | File-format skills should focus on format-specific syntax, examples, and validation. |
| `alirezarezvani/claude-skills` | Deterministic tool skills need dispatch tables, input/output contracts, verification checkpoints, and fixtures. |
