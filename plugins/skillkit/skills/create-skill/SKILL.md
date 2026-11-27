---
name: create-skill
description: "Use when creating a marketplace plugin or a new bundled skill, including discovery, manifests, and validation. For changes to an existing skill use improve-skill."
license: Apache-2.0
compatibility: "Requires Python 3.10+ for the bundled scaffold and link-check scripts. Works in Claude Code and Codex. Needs no network access."
---

# Manage Skills and Plugins

Create and maintain plugins and bundled skills in the
marketplace repository you are working in. A plugin owns its shared package
contract; each child skill owns its task behavior. Make the smallest change
that leaves the selected route usable from the installed skill alone.

## Boundary

This skill is repo-scoped. Do not write to user-local skill/plugin folders or
installed plugin caches. If the current repository is not the marketplace
source, ask which repository owns the plugin and use its existing worktree
or checkout first.

## Choose the Task Guide

| Request | Read |
| --- | --- |
| Create a new plugin package | [`references/create-plugin.md`](references/create-plugin.md) |
| Add one skill to an existing plugin | [`references/create-skill-in-plugin.md`](references/create-skill-in-plugin.md) |
| Change a single skill without changing its package contract, or retire one skill | [`references/maintain-skill.md`](references/maintain-skill.md) |
| Change a plugin-wide package contract, shared runtime, or membership | [`references/maintain-plugin.md`](references/maintain-plugin.md) |
| Split, merge, deprecate, or retire a plugin | [`references/restructure-or-retire-plugin.md`](references/restructure-or-retire-plugin.md) |
| Audit an existing plugin or skill, or investigate a likely hidden base | [`references/audit.md`](references/audit.md) |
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
| How the skills in a plugin divide work, hand off, and finish a job together | [`references/plugin-composition.md`](references/plugin-composition.md) |
| Design cases while authoring or changing a skill | [`references/plugin-skill-workflow/evaluation/lightweight-evals.md`](references/plugin-skill-workflow/evaluation/lightweight-evals.md) |

Read the matching guide, then only the references it routes to. For a change
spanning routes, read each affected guide. Audit-only work reports findings
without editing.

For a stand-alone behavioral evaluation or regression comparison, use the
separate `evaluate-skill` route. This creator route owns any subsequent
instruction change, not the evaluation itself.

## Workflow

| Decision | Rule |
| --- | --- |
| Behavior | For a new skill or a behavior change, agree the contract with the user before writing skill files. Scale the ceremony: skip it for a typo, checkpoint a fully specified request, gate real ambiguity or broad access. |
| Owner | Find the closest existing plugin and skill before adding a new one. A new child changes plugin membership; shared manifests/runtime also belong to the plugin. |
| Runtime shape | Match the task: flexible review needs outcomes and evidence; a fragile mutation needs ordered gates; a knowledge skill needs a retrieval map. Do not impose one workflow template on all three. |
| External objects | When a skill acts on or describes an external object, inspect a representative object and its current read-only schema or workflow before specifying fields, relationships, or states. If access is unavailable, request a sanitized example and mark the contract unverified. |
| Support files | Keep always-needed decisions in `SKILL.md`; route variant or substantial detail to same-skill references. Use scripts for deterministic work, not as a substitute for instructions. |
| Validation | Before finishing any skill you write or edit, run `scripts/check_skill_links.py <skill-dir>` (offline) and fix every finding. For material behavior changes, follow the eval guide. In a marketplace checkout, run `scripts/skill-quality check` and interpret unrun reviews separately. Use `review-security` for changes to scripts, hooks, MCP, permissions, external execution, credentials, provenance, or external sources. |

`references/` is a known decision destination, not a second main workflow.
Keep provenance, extraction matrices, discovery evidence, and maintenance notes
in `maintainer/`, never as runtime reading.

## If Blocked

Inspect safe local alternatives first. If the owner, required source,
integration, or authorization still cannot be resolved, report the specific
blocker and ask for the missing decision. Do not invent permissions, secrets,
field mappings, or upstream rules.
