---
name: create-skill
description: "Use when finding skill ideas in real work, creating a new agent plugin or skill, or designing a new plugin package. For an existing skill review or change use improve-skill; for upstream adaptation use adapt-skill."
license: Apache-2.0
compatibility: "Requires Python 3.10+ for the bundled scaffold and link-check scripts. Works in Claude Code and Codex. Needs no network access."
---

# Manage Skills and Plugins

For reusable task prompts, read [Agent Prompts guidance](references/agent-prompts.md).
Choose the owner from the user's goal; a prompt does not replace an existing
skill merely because both contain instructions.

Create plugins and bundled skills in the
marketplace repository you are working in. A plugin owns its shared package
contract; each child skill owns its task behavior. Make the smallest change
that leaves the selected route usable from the complete installed plugin.

The authoring paths in this guidance use the separate layout: configure the
repository's `.skillkit.json` lint folders to `authoring/docs`, `authoring/specs`,
`authoring/evals`, `authoring/results`, and `authoring/tests`. For an existing
inline-layout repository, resolve its configured locations instead. These paths
are source-repository material and are not expected in an installed plugin.

## Boundary

This skill is repo-scoped. Do not write to user-local skill/plugin folders or
installed plugin caches. If the current repository is not the marketplace
source, ask which repository owns the plugin and use its existing worktree
or checkout first.

## Choose the Task Guide

| Request | Read |
| --- | --- |
| Suggest skills from selected chats, reviews, or work samples | Start with discovery in [`references/behavior-alignment.md`](references/behavior-alignment.md). Return candidates and their recommended owners before designing or building. |
| Create a new plugin package | [`references/create-plugin.md`](references/create-plugin.md) |
| Add one skill to an existing plugin | [`references/create-skill-in-plugin.md`](references/create-skill-in-plugin.md) |
| Review, change, or retire an existing skill | Route to `improve-skill`; use [`references/maintain-skill.md`](references/maintain-skill.md) for its task guide. |
| Change, split, merge, or retire an existing plugin | Route to `improve-skill`; it selects the applicable maintenance or restructuring guide. |
| Audit an existing plugin or skill | Route to `improve-skill`; use [`references/audit.md`](references/audit.md) for its task guide. |
| Find existing skills or compare alternatives before building | Use `find-skills` for a shortlist and `compare-skills` for a source-backed decision. |
| Adapt sources or upgrade upstream behavior | [`references/source-backed.md`](references/source-backed.md) routes to `adapt-skill` |
| Improve from recurring failures or past runs | [`references/evolution.md`](references/evolution.md) |
| Change this `create-skill` skill | [`references/self-change.md`](references/self-change.md) |

Some guides apply across those tasks. The task guide says when to use each; read one directly
when the request is only about it.

| Concern | Read |
| --- | --- |
| Before creating a skill or changing its observable behavior: the preflight, which includes the check that a skill is warranted | [`references/behavior-alignment.md`](references/behavior-alignment.md) |
| Choose the right instruction, operation, or composition pattern | [`references/authoring-patterns.md`](references/authoring-patterns.md) |
| Tighten a skill's instructions, or prune after a model change | [`references/justify-and-prune.md`](references/justify-and-prune.md) |
| Review naming families, repository domains, plugin boundaries, and cross-plugin journeys | [`references/ecosystem-design.md`](references/ecosystem-design.md) |
| Select a visual for plugin design, change impact, or evaluation review | [`references/visual-design.md`](references/visual-design.md) |
| Before adding a skill or changing plugin membership, compare neighboring skills, shared knowledge, and handoffs | [`references/plugin-composition.md`](references/plugin-composition.md) |
| Design cases while authoring or changing a skill | [`references/plugin-skill-workflow/evaluation/lightweight-evals.md`](references/plugin-skill-workflow/evaluation/lightweight-evals.md) |

For a naming or discovery request, read the naming taxonomy in
[`repo-conventions.md`](references/plugin-skill-workflow/repo/repo-conventions.md)
and the [discovery audit](references/plugin-skill-workflow/discovery/discovery-audit.md).
For a marketplace-wide naming or consolidation review, also use the ecosystem guide.

Read the matching guide, then only the references it routes to. For a change
spanning routes, read each affected guide. Audit-only work reports findings
without editing.

For a stand-alone behavioral evaluation or regression comparison, use the
separate `evaluate-skill` route. This creator route owns the draft until agreement and delivery. Once the task
is to fix a regression in an existing skill, route the change to `improve-skill`.
A focused addition belongs here. If that addition also transfers an existing
route or changes a shared package contract, `improve-skill` leads the migration
and uses this route for the new capability.

## Workflow

| Decision | Rule |
| --- | --- |
| Behavior | For a new skill or a behavior change, agree the contract with the user before writing skill files. Scale the ceremony: skip it for a typo, checkpoint a fully specified request, gate real ambiguity or broad access. |
| Plugin design | For a new plugin or material plugin-wide change, design representative journeys, capabilities, ownership and shared contracts before deciding skill boundaries; evaluate the journeys as well as individual skills. Use `plugin-composition.md`. |
| Owner | Find the closest existing plugin and skill before adding a new one. A new child changes plugin membership; shared manifests/runtime also belong to the plugin. |
| Runtime shape | Match the task and intended environments: flexible review needs outcomes and evidence; a fragile mutation needs ordered gates; a knowledge skill needs a retrieval map. For skills needing execution or persistence, use the authoring-patterns guide to choose and verify the user's actual environment and settings flow. Do not impose one workflow template on all three. |
| External objects | When a skill acts on or describes an external object, inspect a representative object and its current read-only schema or workflow before specifying fields, relationships, or states. If access is unavailable, request a sanitized example and mark the contract unverified. |
| Support files | Keep always-needed decisions in `SKILL.md`; route variant or substantial detail to same-skill references. Use scripts for deterministic work, not as a substitute for instructions. |
| Prompt coverage | Where `lint.require-prompt-coverage` is enabled, verify two distinct Agent Prompt packages declare the new skill and give it a real task. Use the Agent Prompts guidance. |
| Validation | Before finishing any skill you write or edit, run `scripts/check_skill_links.py <skill-dir>` (offline) and fix every finding. For material behavior changes, follow the eval guide. In a marketplace checkout, run `skillkit check` or the repository equivalent and interpret unrun reviews separately. Use `review-security` for changes to scripts, hooks, MCP, permissions, external execution, credentials, provenance, or external sources. |

`references/` is a known decision destination, not a second main workflow.
Keep provenance, extraction matrices, discovery evidence, and maintenance notes
in repository authoring material, never as runtime reading.

## If Blocked

Inspect safe local alternatives first. If the owner, required source,
integration, or authorization still cannot be resolved, report the specific
blocker and ask for the missing decision. Do not invent permissions, secrets,
field mappings, or upstream rules.
