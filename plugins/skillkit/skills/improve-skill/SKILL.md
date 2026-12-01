---
name: improve-skill
description: Review, improve, restructure, or retire an existing agent skill or plugin. Use when changing existing skill behavior or investigating its quality; use create-skill for a new skill.
license: Apache-2.0
compatibility: Works in Claude Code and Codex. Uses the shared authoring guidance bundled with this plugin.
---

# Improve an existing skill

For a substantial change or review, first read [visual design](../create-skill/references/visual-design.md); use its guidance to present the behavior change and affected consumers. Identify the owning marketplace and inspect the existing skill, related plugin contract, usage evidence, and tests. Agree on the observable behavior and preserve existing work. For a review-only request, report findings without editing.

For naming or discovery work, first identify the selected catalog and its known
capabilities. Treat skills installed elsewhere as possible neighbors, not proven
conflicts. Consider a cohesive entry point with per-action permissions as well as
splitting it. If a name can obscure a supported capability, propose a broader
name; descriptions alone do not fix the name. Distinguish explicit authorization
from missing or additional approvals, subject to governing instructions. Read
the [naming taxonomy](../create-skill/references/plugin-skill-workflow/repo/repo-conventions.md#skill-naming-taxonomy)
and [discovery audit](../create-skill/references/plugin-skill-workflow/discovery/discovery-audit.md).
For repository-wide work or work affecting another plugin, read [ecosystem design](../create-skill/references/ecosystem-design.md).

Lead changes to existing skills, existing package contracts, and migrations
that move or retire an existing route. For a mixed change, use `create-skill`
for the new capability and keep the existing-behavior migration with this route.
A focused addition that leaves the existing contract intact belongs to `create-skill`.

For a review of skill boundaries, an update that affects another skill, or
a merge, rename, or removal, use the [plugin composition review](../create-skill/references/plugin-composition.md#review-the-affected-journey-before-changing-a-skill).
Trace which requests, rules, and handoffs would be affected before editing.
For a removal, map surviving behavior and check known callers before retiring the route.

Read the applicable shared guide bundled with this plugin: [maintain a skill](../create-skill/references/maintain-skill.md), [maintain a plugin](../create-skill/references/maintain-plugin.md), [audit](../create-skill/references/audit.md), or [restructure or retire](../create-skill/references/restructure-or-retire-plugin.md). Use [authoring patterns](../create-skill/references/authoring-patterns.md) and [behavior alignment](../create-skill/references/behavior-alignment.md) as relevant. For source-backed adaptation use `skillkit:adapt-skill`; for independent behavior evaluation use `skillkit:evaluate-skill`. If an optional peer route is unavailable, continue the safe work within the current scope and report the missing evaluation or review; do not claim the peer ran.

For an isolated finding, make a bounded revision and recheck it. For a
repeatable fix-and-evaluate loop, stop after two revisions or earlier when
remaining failures need a different remedy. Report what remains.

When `lint.require-prompt-coverage` is enabled, check that affected skills still
have two distinct Agent Prompt callers after an update or retirement.

Implement authorized changes, validate local references and repository checks, and assess behavioral regressions with suitable evidence. Report the outcome, checks run, and any unverified behavior.
