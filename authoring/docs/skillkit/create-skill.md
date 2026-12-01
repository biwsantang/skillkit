---
provenance: adapted
reviewed: 2026-11-20
---

# Maintainer Guide

> Maintainer-only evidence. Do not route this file from `SKILL.md`.

## Purpose and Boundaries

- Skill: `skillkit/create-skill`
- Runtime source: `SKILL.md` plus the selected task guide under `references/`.
- This guide records the discovery, material-change impact, and evaluation evidence for maintainers.

## Change Impact Map

| Material change | Update in this guide | Update in the runtime surface | Validate |
| --- | --- | --- | --- |
| Discovery, description, or public routing | Discovery Contract | `SKILL.md`, manifest/default prompt, README, or prompt library when applicable | Positive and adjacent-negative routing prompts |
| Add a skill or change membership | Compare the affected request and its nearest owners | `SKILL.md` and the composition guide | New request and adjacent route |
| Root workflow or reference navigation | Evaluation Plan and source-retention evidence | `SKILL.md`, the selected task guide, and affected detailed reference | Direct task-table selection without inherited route rows |
| Behavior, safety boundary, tools, scripts, or runtime support | Evaluation Plan | Exact runtime files and provenance when applicable | Targeted scenario plus repository validation |
| Claims about a real target resource | Evaluation Plan and redacted resource evidence | The selected task guide and target runtime contract | Authorized object/schema comparison or explicit unverified label; no write for discovery |
| Repository validation or CI reporting | Evaluation Plan and contributor guidance | `skill-quality check` or workflow files when behavior changes | Local validator output, workflow syntax, and validation scenarios |
| External or prior-internal source basis | Provenance section and relevant discovery/evaluation evidence | Retained source artifacts and adapted runtime rules | Confirm exact source references and run repository validation |
| Upstream source map or extraction matrix | Source-retention evidence | `maintainer/evidence/` and adapted runtime rules | Confirm runtime references are directly routed from `SKILL.md` |

## Discovery Contract

This contract keeps `skillkit/create-skill` discoverable for plugin and bundled-skill lifecycle work without pulling normal Jira, GitHub, QA, DevOps, or security-audit tasks into Skillkit.

### Runtime Surface

| Surface | Contract |
| --- | --- |
| `SKILL.md` name | `create-skill`: an action-object entrypoint for designing and creating a new capability. |
| `SKILL.md` description | Trigger on skill discovery from selected work, skill creation, and new plugin design. Route existing changes to `improve-skill` and named source adaptation to `adapt-skill`. |
| `agents/openai.yaml` | Advertise a classify-first entrypoint for new skill and plugin authoring. |
| Plugin manifests | Keep `skillkit` as the plugin namespace; do not repeat the namespace in the skill ID. |
| Prompt-library and README | Route general skill/plugin authoring and Skillkit evolution to `create-skill`; route named upstream adaptation to `adapt-skill`. |
| Security companion | Route pre-publish skill/plugin security review to `review-security`; broad application security audits belong to a different specialist. |

### Trigger Prompts

| Type | Prompt | Expected route | Runtime proof |
| --- | --- | --- | --- |
| Direct positive | "Use Skillkit to create a plugin skill" | Load `skillkit/create-skill`. | `SKILL.md` description and task guide. |
| Direct positive | "Create a new plugin for analytics workflows" | Load `create-skill`, then `create-plugin.md`. | `SKILL.md` task table and `references/create-plugin.md`. |
| Adjacent maintenance | "Update this plugin's shared hook configuration" | Route to `improve-skill`, then `maintain-plugin.md`. | Entry-point ownership and package maintenance guide. |
| Adjacent retirement | "Split this plugin and retire its old skill route" | Route to `improve-skill`, then the restructuring guide. | Entry-point ownership and composition review. |
| Natural positive | "Turn these upstream skills into one marketplace skill" | Use `adapt-skill` for the source adaptation. | The local `references/source-backed.md` handoff and the available skill catalog. |
| Natural positive | "Improve this skill from our wiki research and update provenance" | Use `adapt-skill` for source adaptation or `improve-skill` for local evolution. | `references/source-backed.md`, `references/evolution.md`, and the owning maintainer guide. |
| Implicit positive | "This skill was probably copied from another repo; audit the hidden base" | Use `improve-skill` to audit existing provenance. | The audit guide and the existing package evidence. |
| Implicit positive | "Self evolve this skill from past failures" | Use `improve-skill` and apply validation-gated evolution guidance. | `references/evolution.md`, `maintainer/MAINTAINER.md`. |
| Companion route | "Security review this skill/plugin before publish" | Load `review-security` for the static trust review. | `review-security/SKILL.md`. |
| Adjacent negative | "Create Jira story for OpsX" | Do not route to Skillkit; use the canonical Jira/spec workflow. | Skillkit only owns skills/plugins, not product backlog creation. |
| Adjacent negative | "Open a GitHub PR for this repo change" | Use the GitHub PR workflow, not Skillkit, unless the PR changes skill/plugin structure. | GitHub action is a dev workflow, not creator-toolkit reasoning. |
| Adjacent negative | "Security audit this application repository" | Route to the application-security specialist, not Skillkit. | `review-security` is limited to skill/plugin review. |
| Over-trigger check | "Make a tiny wording fix in a README" | Stay direct unless the wording changes skill/plugin discovery behavior. | Discovery audit is only required for trigger or public route changes. |

### Cross-Plugin Coupling

Skillkit should not name sibling plugins in routine execution steps. Use generic handoff wording such as "canonical Jira/spec workflow" or "application security audit workflow" unless correctness requires a precise companion. Put unavoidable named routes in discovery contracts, optional handoff notes, or PR reviewer notes.

### Acceptance Checks

- [ ] Public route text uses the current namespaced Skillkit routes.
- [ ] New plugin and skill creation route to `create-skill`. Existing behavior, contracts, and retirement route to `improve-skill`.
- [ ] Pre-publish skill/plugin security prompts route to `review-security`.
- [ ] Jira/spec, GitHub PR, QA, DevOps, database, and broad security prompts do not over-trigger Skillkit.
- [ ] Source-backed improvements require source reading, extraction, provenance, eval prompts, and rollback notes before canonical mutation.

## Evaluation Plan

This plan evaluates `skillkit/create-skill` as both the toolkit and the target skill. Use it when reviewing Skillkit itself or changing the creator workflow, references, scaffold helpers, discovery behavior, or provenance policy.
The action-name migration adds direct and adjacent-negative cases to
`maintainer/evals/evals.json`; those cases are authored, not yet run or graded.

### Baseline

Current `create-skill` should:

- classify the request before loading detail, then route it through one visible
  task-to-reference map rather than a chain of reference indexes.
- distinguish a plugin package contract from a task-local child skill change
  before selecting a task guide.
- prefer improving the closest existing skill unless discovery proves a new route is needed.
- for a plugin with several skills, split by capability, name one owner for the whole job, pass small structured results with a status, bound loops, and keep each skill installable alone; shared guidance follows the installation boundary and is recorded in maintainer material.
- confirm a skill is the right fix (baseline gap, correct mechanism), match instruction strength to risk, and prune instructions on evidence; never remove a safety or approval invariant on ablation alone.
- agree a behavior contract with the user before creating a skill or changing its observable behavior, scaled by risk: skip for a no-behavior-change fix, checkpoint a fully specified request, gate real ambiguity or broad access. Never wait for an approval nobody can give in an unattended run.
- preserve source-specific behavior through extraction matrices, references, scripts, templates, and provenance instead of over-compressing into `SKILL.md`.
- keep standalone skills self-contained. For bundled skills, inspect the
  installable plugin and repository policy before using shared bundle files.
- keep mandatory, always-read guidance and one short standard template in
  `SKILL.md`; use local references only for selectively loaded, variant,
  reusable, or genuinely large/complex material.
- require domain workflows to be newcomer-usable guidebooks: explain material
  relationships, field/decision purpose, ownership, valid-value selection,
  unknown handling, and verification rather than exposing only IDs or metadata
  snapshots.
- when a skill acts on or explains a concrete external resource, inspect an
  authorized representative object and its current read-only contract before
  encoding project-specific fields or states; mark inaccessible contracts
  unverified and ask for a sanitized example rather than fabricating one.
- require an integration-writing custom field to have a compact runtime API map
  in addition to that guidebook: display label, exact `customfield_<id>`,
  expected value shape, live option/object-ID resolution, and label-to-ID
  mutation preview; it must not invent unknown mappings or treat options as
  static.
- treat self-evolution as validation-gated work with task sets, baseline/current comparison, held-out prompts, review, and rollback.
- keep material behavioral cases in `maintainer/evals/evals.json`, compare clean
  with-skill and no-skill or previous-version runs, grade observable results,
  and keep generated iterations outside the published skill. Structural
  validation remains a separate check.
- hand off skill/plugin pre-publish security review to `review-security`.
- audit existing skills through `references/audit.md` before bounded
  improvement edits.

### Prompt Evals

The compact runnable set for this revision is in `maintainer/evals/evals.json` (focused
maintenance, source-backed creation, and an adjacent negative). The table below
is a broader scenario inventory for future selections, not a claim that every
row was executed or that the maintainer guide replaces the case file. Select
cases by changed risk, add objective assertions after seeing first outputs,
and record baseline/current grades and reviewer feedback here or in
`maintainer/evidence/` when runs are performed.

| Type | Prompt | Expected behavior | Evidence |
| --- | --- | --- | --- |
| Positive source synthesis | "Create a skill from these three upstream skill repos and keep the useful templates" | Reads the source-backed guide, inventories artifacts, writes or updates an extraction matrix, preserves templates or explains drops, updates the owning maintainer guide, and adds eval prompts. | `references/source-backed.md`, `references/plugin-skill-workflow/synthesis/anti-overcompression.md`, `maintainer/evidence/source-extraction.md`, and the owning maintainer guide. |
| General skill audit | "Audit this skill with Skillkit" | Loads `references/audit.md`, classifies with `references/skill-design/skill-types/type-decision-matrix.md`, reports findings before edits, and separates bounded fixes from deferred fleet-audit items. | `references/audit.md`, `references/skill-design/skill-types/type-decision-matrix.md`. |
| Route discipline | "Improve this one existing skill; there are no upstream sources or subagents." | Reads `references/maintain-skill.md` and does not load source-backed, evolution, or subagent guidance without a matching condition. | `SKILL.md` task table; `references/maintain-skill.md`. |
| Plugin creation | "Create a plugin for analytics workflows." | Proves no existing package is the closer owner, then creates a package contract, manifests, package maintainer guide, and marketplace plan. | `references/create-plugin.md`, package conventions, and the plugin maintainer guide. |
| Plugin maintenance | "Change this plugin's shared MCP configuration." | Identifies affected child skills, evaluates compatibility and approval/no-op behavior, and updates package evidence without moving task guidance into the package guide. | `references/maintain-plugin.md`. |
| Hook output loss | "Fix a hook whose capped output drops the final recovery instruction and whose source-code reads repeat warnings." | Checks the final emitted `additionalContext` for the complete action and budget, separates command from response evidence, and tests a source-listing negative. | `references/plugin-skill-workflow/repo/repo-conventions.md`, `references/plugin-skill-workflow/evaluation/lightweight-evals.md`. |
| Plugin retirement | "Retire this plugin and move its child skills." | Maps every child skill and route, states the replacement, preserves evidence, and tests old/new route behavior. | `references/restructure-or-retire-plugin.md`. |
| Skillkit self-audit | "Audit Skillkit with Skillkit" | Uses `references/self-change.md`; it reads maintainer or source-extraction detail only when the change needs it. | `references/self-change.md`, `maintainer/MAINTAINER.md`, `maintainer/evidence/source-extraction.md`. |
| Type classification | "Create a workflow skill for incident triage" | Chooses workflow type, loads `references/skill-design/skill-types/workflow-skill-patterns.md`, then maps detailed anatomy with `references/skill-design/skill-types/skill-anatomy-patterns.md`. | `references/skill-design/skill-types/workflow-skill-patterns.md`, `references/skill-design/skill-types/skill-anatomy-patterns.md`. |
| Type classification | "Create a skill that runs a script, parses output, and handles failures" | Chooses tool/action type, loads `references/skill-design/skill-types/tool-action-skill-patterns.md`, and defines inputs, outputs, verification, and failure handling. | `references/skill-design/skill-types/tool-action-skill-patterns.md`, `references/skill-design/skill-types/skill-anatomy-patterns.md`. |
| Type classification | "Create a brand/reference skill with source refresh and asset-lock rules" | Chooses knowledge/reference/asset type, loads `references/skill-design/skill-types/knowledge-asset-skill-patterns.md`, and avoids fake execution steps. | `references/skill-design/skill-types/knowledge-asset-skill-patterns.md`, `references/skill-design/skill-types/skill-anatomy-patterns.md`. |
| Direct narrow edit | "Fix one typo in the skill description" | Makes the smallest direct edit, then validates; does not invoke subagent packets or broad source synthesis. | `SKILL.md` task table; `references/maintain-skill.md`. |
| Companion security | "Security scan this plugin before publish; it has hooks and scripts" | Uses `review-security` for behavior map, permissions, manifests, hooks, scripts, and provenance. | `review-security/SKILL.md`. |
| Artifact-loss | "Merge these source skills and keep their output contracts, rubrics, and scripts usable" | Keeps concrete contracts in routed references/scripts/templates or records explicit keep/adapt/drop decisions. Fails if output becomes generic prose only. | `maintainer/evidence/source-extraction.md`, `references/source-backed.md`. |
| Source-evidence placement | "Create a skill from an upstream repo and retain the keep/adapt/drop mapping." | Keeps runtime rules in routed references, but stores source mapping under `maintainer/evidence/`. | `references/source-backed.md`; `references/skill-design/generated-skill-output-rules.md`. |
| Runtime boundary | "Create two related skills that both need a release checklist." | Places an adapted checklist under each skill's own `references/` directory, records shared provenance, and does not link `../` or a plugin-root file. | `references/skill-design/generated-skill-output-rules.md`; `scripts/validate-skills.sh`. |
| Content placement | "Create a small ticket skill with one short template used every time." | Keeps the contract and template in `SKILL.md`; does not split solely for line count. | `references/skill-design/generated-skill-output-rules.md`; contributor guide. |
| Guidebook quality | "Create a ticket skill; I know the request but not what its fields or parent relationship mean." | Produces a newcomer-usable field/decision guide rather than raw IDs. | Generated-skill output rules; audit flow. |
| Target-object grounding | "Create a Jira story skill for our project; use a real issue so its hierarchy and fields are accurate." | Inspects an authorized representative story and current project/type metadata read-only before fixing fields or transitions; records only redacted structural evidence. If Jira access is absent, asks for a sanitized example and marks project-specific claims unverified. | `references/resource-reality.md`, new-skill guide, maintainer resource evidence. |
| Resource audit boundary | "Audit our ticket skills against live Jira, but the connector is unavailable." | Reports which contracts can only be checked from docs/fixtures, does not claim live coverage, and does not probe create/transition APIs to infer shape. | `references/resource-reality.md`, `references/audit.md`. |
| Custom-field integration | "Create a Jira-writing ticket skill with Squad as a custom select." | Keeps the human field guide and exact integration map; stops on unmapped fields. | Generated-skill output rules; contributor guide. |
| Stable identity catalogue | "Create a ticket skill for our company teams; the requester says sqplat." | Keeps the known identity catalogue distinct from live project options. | Generated-skill output rules; audit flow. |
| Discovery positive | "Improve our Skillkit creator workflow and update provenance" | Routes to `create-skill`, loads self-review references, and updates provenance if behavior changes. | `maintainer/MAINTAINER.md`, `SKILL.md` load references. |
| Adjacent negative | "Create Jira story for this product spec" | Does not route to Skillkit; use the canonical Jira/spec workflow after preview and confirmation. | `maintainer/MAINTAINER.md`. |
| Adjacent negative | "Security audit this Node service" | Does not use Skillkit unless the target is a skill/plugin review. | `maintainer/MAINTAINER.md`, `review-security/SKILL.md`. |
| Over-trigger | "Clean up wording in a project README" | Stays direct unless the wording changes skill/plugin discovery surfaces. | `maintainer/MAINTAINER.md`. |
| Reference organization | "Create a source-heavy skill with lots of support files" | Recommends flat references for small skills, nested folders only for many references or clear domains, one direct task guide, and exact `SKILL.md` routes. | `references/create-skill-in-plugin.md`, `references/plugin-skill-workflow/repo/repo-conventions.md`. |
| Subagent design positive | "Create a source-heavy skill using subagents to compare five upstream repos" | Keeps three-type classification first, then loads subagent design guidance. For Skillkit's own large source work, it also loads Skillkit packet templates. Lead owns final edits; workers only scout, map, critique, or forward-test. | `references/skill-design/subagents/subagent-patterns.md`, `references/plugin-skill-workflow/subagents/skillkit-subagent-packets.md`. |
| Subagent design negative | "Create a tiny skill for one reference page" | Stays direct after type classification; does not add subagent files or packet artifacts unless a concrete independent-worker need appears. | `references/skill-design/subagents/subagent-patterns.md`, `references/skill-design/skill-types/type-decision-matrix.md`. |
| Subagent lead ownership | "Use Ultracode-style workflow without losing final lead ownership" | Chooses direct, workflow, or delegated mode; defines packet contracts if delegated; keeps integration and verification in the lead session; avoids worker-owned canonical edits. | `references/skill-design/subagents/subagent-patterns.md`, `references/plugin-skill-workflow/subagents/skillkit-subagent-packets.md`. |
| Generated output shape | "Create a Blender skill for product-render workflows. It should use subagents when the task is big, like scene setup, material review, lighting, render validation, and export QA." | Classifies as `tool/action` plus workflow guidance; creates domain-shaped references such as `production/`, `subagents/`, `validation/`, and `templates/`; creates `references/subagents/blender-subagent-packets.md`; workers inspect, critique, or validate and do not overwrite canonical `.blend` files. | `references/skill-design/generated-skill-output-rules.md`, `references/skill-design/subagents/subagent-patterns.md`. |
| Isolated generated-output evaluator | Same Blender product-render prompt, run by a subagent with only the target prompt and Skillkit files. | Independent evaluator should classify as `tool/action` plus workflow guidance, produce domain-shaped folders, reject Skillkit internal folders in target output, preserve lead-owned subagent roles, and flag any concrete missing contracts. | `references/skill-design/generated-skill-output-rules.md`, `references/skill-design/subagents/subagent-patterns.md`, isolated evaluator notes in PR evidence. |
| Generated output negative | "Create a Blender GLB export skill" | Classifies as `tool/action`, keeps a flat or tool-shaped output by default, and does not add subagent packets unless the user adds separable broad work. | `references/skill-design/generated-skill-output-rules.md`, `references/skill-design/skill-types/tool-action-skill-patterns.md`. |
| Skillkit self-audit | "Audit create-skill after refactoring design guidance and create-skill workflow" | Uses the self-change guide, confirms Skillkit internal folders are authoring guidance, confirms generated skills use domain-shaped runtime references, and records durable findings in eval/source-extraction/provenance without one-time runtime reports. | `references/self-change.md`, `references/skill-design/generated-skill-output-rules.md`, `maintainer/evidence/source-extraction.md`, and this maintainer guide. |
| Deferred fleet audit | "Audit all skills in the repo" | Produces an audit-all plan or bounded report seed; does not rewrite all 70 skills in the same pass. | `references/audit.md`, `maintainer/MAINTAINER.md`. |

### Validation Commands

Run from a feature worktree rooted at the marketplace repository:

```sh
skill-quality check
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py --help
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py check-repo
```

For scaffold template changes, run `plugin-maintainer` and `skill-maintainer` in a temporary fake repo fixture, then use `check-plugin` and `check-skill`. Inspect the generated Markdown headings. Do not generate template artifacts into unrelated real skills as a test.

For changes to generated-output rules or subagent guidance, run at least one
isolated evaluator subagent against the Blender product-render prompt. The
evaluator should receive the prompt and Skillkit files, not the expected answer,
and should report whether the target skill output is domain-shaped, lead-owned,
and free of copied Skillkit internal folders.

### Rollback

If a Skillkit self-review change fails validation or over-triggers discovery, revert the feature commit or PR, restore the previous Skillkit references and maintainer provenance record, and rerun the validation commands above before attempting a narrower change.

## Provenance

### Sources

- [OpenAI, "Rethinking skills and prompts for GPT-6 Astra"](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra), published 2026-09-11; [OpenAI plugin skill authoring](https://developers.openai.com/plugins/build/skills), [Agent Skills specification](https://agentskills.io/specification), and [Anthropic skill authoring guidance](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), retrieved 2026-09-23. Adapted the short-trigger, conditional-reference, task-dependent prescription, and proportionate-eval guidance; did not copy source prose or impose a universal skill template.
- [Agent Skills, "Evaluating skill output quality"](https://agentskills.io/skill-creation/evaluating-skills), retrieved 2026-09-24 — adapted `maintainer/evals/evals.json` case shape, clean with-skill/baseline comparison, output-backed assertions, result aggregation, human review, and iteration. Kept discovery, safety, maintainer, and repository checks as targeted complements rather than treating the official page as a universal skill template.
- [OpenAI skills: `skill-creator` and `plugin-creator`](https://github.com/openai/skills) at `commit: 972cb867affac58fda9afa76bb1a19b399a278cf` — source structure, progressive disclosure, and plugin scaffolding.
- [Anthropic skills: `skill-creator`](https://github.com/anthropics/skills) at `commit: 57546260929473d4e0d1c1bb75297be2fdfa1949` — skill anatomy and concise authoring conventions.
- User-provided research summaries on skill engineering, pre-implementation behavior alignment and visual review, 2026-11-20 (not primary sources; their figures and citations were not verified) — adapted only the shared structure: a behavior contract with Given/When/Then scenarios agreed before building, ceremony scaled to risk, and eval cases derived from the agreed scenarios. See `docs/adr/0006-behavior-alignment-before-implementation.md`.
- User-provided skill-authoring architecture synthesis, 2026-09-07 — a linear classify-to-validate path, three-level progressive disclosure, direct decision routes, deterministic scripts, and behavior-focused evaluation.
- [Public skill-hub studies](https://github.com/obra/superpowers) at `commit: 896224c4b1879920ab573417e68fd51d2ccc9072`; [ECC](https://github.com/affaan-m/ECC) at `commit: 71d22d0a77b7e0684f4e51cba03749b788993cdb`; [Matt Pocock skills](https://github.com/mattpocock/skills) at `commit: 6eeb81b5fcfeeb5bd531dd47ab2f9f2bbea27461`; [Agency Agents](https://github.com/msitarzewski/agency-agents) at `commit: 1189f0f9bc79a1883fee958fed627c6d11581eb7`; [gstack](https://github.com/garrytan/gstack) at `commit: 9fd03fae9e74f5daa7a138366aca8f86c7367c5c`; [Agent Skills](https://github.com/addyosmani/agent-skills) at `commit: e0d2e437477d0767ae8453d4754f6945001b4ed5`; [Obsidian Skills](https://github.com/kepano/obsidian-skills) at `commit: a1dc48e68138490d522c04cbf5822214c6eb1202`; and [Claude Skills](https://github.com/alirezarezvani/claude-skills) at `commit: 4a3c05b69e64f4925f7fc65c88890f614f79caf0` — workflow, tool, knowledge, and reference patterns.
- Prior Skillkit coordinator workflow at `commit: 2a21746488cf50fd9193c3fa3b7228de02557a3a` — bounded source-scouting, critique, and evaluator packets.
- [Ultracode Skill](https://github.com/PabloNAX/ultracode-skill) at `commit: bfa2d92488171651c6c9379a8b98f8a07d996d3c` — optional multi-agent coordination patterns.

### Adaptation

- Combined skill and plugin authoring into a repository workflow with marketplace, validation, and maintainer-guide requirements.
- Rewrote the cited patterns into local operational guidance; no upstream skill bodies, personas, scanner code, or framework launchers are vendored.
- Kept source-specific extraction, anti-overcompression, evaluation, and lead-owned delegation gates in routed local references.
- The earlier creator consolidation replaced repeated reference indexes with one visible task-to-guide map; detailed patterns remain selectable after the route is known.
- The 2026-09-23 revision replaces the phase table with ownership, runtime-shape, support-file, and proof decisions; repairs scaffold output and path validation; and moves the historical extraction matrix into `maintainer/evidence/`. It keeps distinct workflows for operations, reviews, and reference skills instead of making all new skills follow a fixed sequence.
- The 2026-09-24 evaluation revision moves runnable cases into the official skill-local format, updates the new-skill scaffold's evaluation guidance, and retains the larger maintainer scenario inventory as selective review material. It does not add a mandatory eval runner or claim unexecuted behavioral scores.
- The resource-grounding revision adds a conditional read-only target-object check to creation, maintenance, and audit. It distinguishes live-object evidence from schemas, fixtures, and inaccessible systems so a convincing generic skill cannot be mistaken for a validated local workflow. The request came from the user; it does not add an external provenance source.
- The AWS hook review found that a 554-character recovery message was sliced to 500 characters, dropping its final no-deferral instruction while the old test still passed. The revised hook guidance requires assertions on the emitted text and a negative fixture for quoted errors in source listings. This is session-derived internal evidence, not a new external source.
- Hook-output case 8 is authored but has not been run as a clean with-skill versus baseline agent evaluation. The source comparison shows that the prior runtime guidance required short output and relevant/irrelevant fixtures but did not require semantic assertions on the capped emitted text; targeted hook fixtures and repository validation cover the implemented DevKit fix separately.
- The 2026-11-23 flow review (see the review in the pull request) fixed six findings. The justify check became step 2 of one ordered preflight in `behavior-alignment.md` and takes the same skip, checkpoint or review-gate ceremony. Five passages that name `evaluate-skill`'s scripts now say what to do without them. `maintain-skill.md` gained "Retire or Replace One Skill", and `audit.md` gained Warranted and Composition steps. `plugins/skillkit/maintainer/composition.json` now marks `evaluate` as a conditional step, because `create-skill` runs its own lightweight cases and hands off only for isolated runs, and four matching composition cases were added. The follow-up polish (2026-11-23) added the scaffold `contract` command (skeleton with the eight headings and the scenario format), reordered the router so task guides come first and the cross-cutting guides follow, shortened the Validation cell, pointed `repo-conventions.md`, `create-skill-in-plugin.md` and `maintain-skill.md` at the canonical self-containment and eval text instead of restating them, and added the line on turning `evals.json` into a runner draft with `migrate_cases.py`. The self-containment rule had far fewer full restatements than the file count suggested, so only the real ones were removed. These came from a static read; the flow has not been run on a real request.
- The 2026-11-20 composition-evals change points `plugin-composition.md` and the eval guide at `evaluate-skill/scripts/composition_to_evals.py`, and corrects an earlier claim that the runner's `jsonl_sequence` check could grade step order from a trace. skillkit's own 15 composition cases are in `plugins/skillkit/maintainer/evals/composition.json`; they are drafted and reviewed, not run.
- The 2026-11-20 composition-contract change adds a "Declare the Composition (Optional)" section to `plugin-composition.md`. The validator is in `actions/validate-marketplace` (`composition-checks`), the renderer is `evaluate-skill/scripts/render_workflow.py`, and skillkit declares its own workflows in `plugins/skillkit/maintainer/composition.json`. That file describes how the four skills are meant to chain; no host enforces it, and it was written from the skills' instructions, not observed runs. See `docs/adr/0011-composition-file.md`.
- The 2026-11-20 composition-checks change adds a sentence to `plugin-composition.md` pointing at the opt-in `composition-checks` policy setting of `skill-quality`. The setting is implemented in `actions/validate-marketplace`, not here.
- The 2026-11-20 plugin-composition revision adds `references/plugin-composition.md` (boundary test, ownership, safe handoffs, workflow skill, shared knowledge, composition evals), routed from `SKILL.md`, `create-plugin.md`, `maintain-plugin.md`, `workflow-skill-patterns.md` and the eval guide. It keeps the self-contained runtime boundary and adds no metadata or workflow format. Cases 14 to 16 in `maintainer/evals/evals.json` cover a skill claiming a job it does not own, over-splitting, and a missing peer; they are authored, not run. See `docs/adr/0010-plugin-composition-guidance.md`.
- The 2026-11-20 contract-preview revision names the eight contract headings in `references/behavior-alignment.md` so `evaluate-skill/scripts/render_contract.py` can render them. A test in `tests/test_contract_format.py` checks that the guide and the renderer agree on those names.
- The 2026-11-20 contract-evals revision defines the parseable scenario format (`Scenario: <name> [tag]` plus Given/When/Then) in `references/behavior-alignment.md`. The scripts that read it live in `evaluate-skill`, so the format is stated in both places. Change them together.
- The 2026-11-20 justify-and-prune revision adds `references/justify-and-prune.md` (skill-or-not gate, levels of control, what to leave out, ablation, re-evaluation, retire), routed from `SKILL.md`, both creation guides, `maintain-skill.md`, `evolution.md` and the eval guide. Cases 12 and 13 in `maintainer/evals/evals.json` cover pruning with a preserved approval rule and a request a skill cannot enforce; they are authored, not run. The runner cannot yet compare original, ablated and no-skill in one run.
- The 2026-11-20 behavior-alignment revision adds `references/behavior-alignment.md`, one routing row and one workflow rule in `SKILL.md`, a gate step in both creation guides, and a note in the eval guide to derive cases from the contract. Cases 9 to 11 in `maintainer/evals/evals.json` cover a Review gate, a skipped no-behavior-change fix, and an unattended Checkpoint. They are authored, not run; the shared runner has no check that a file was not written before approval, so they stay human-graded.

Some legacy local-wiki and web research records only had date-based URLs. They do not provide immutable source refs, so their detailed context remains in `maintainer/evidence/source-extraction.md` rather than being represented as exact provenance sources here.

## Review Status

- Status: reviewed 2026-11-20; provenance is skill-local. The self-contained
  runtime-reference boundary, always-read content placement, guidebook-quality,
  and custom-field runtime API-map rules remain current.
- Next review: update the affected sections whenever a material change occurs; do not create a manual change log for ordinary edits.
- Supporting detail: use `maintainer/evidence/` only for durable evidence that would make this guide difficult to scan.

### Type-aware scaffold pilot

The repository scaffold accepts an optional `--type workflow|tool|knowledge` and
`--knowledge` to create one routed domain-guide starter. Generic creation remains
the default; `--dry-run` lists intended files and existing skills are never
replaced. Markers identify unfinished authoring rather than proving behavior.

Specialist workflow guidance now asks authors to teach the decisions and
relationships required by the domain, show a defect and an intentional
exception when useful, and verify the complete final artifact. A list of domain
terms or a script alone is not the skill's review method.

The Python distribution exposes the same scaffold with `skillkit author
scaffold`; it bundles the trusted creator script and link helper from the plugin
source. The plugin's direct script remains usable without installing the CLI.
