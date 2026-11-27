---
name: improve-skill
description: Review, improve, restructure, or retire an existing agent skill or plugin. Use when changing existing skill behavior or investigating its quality; use create-skill for a new skill.
license: Apache-2.0
compatibility: Works in Claude Code and Codex. Uses the shared authoring guidance bundled with this plugin.
---

# Improve an existing skill

Identify the owning marketplace and inspect the existing skill, related plugin contract, usage evidence, and tests. Agree on the observable behavior and preserve existing work. For a review-only request, report findings without editing.

Read the applicable shared guide bundled with this plugin: [maintain a skill](../create-skill/references/maintain-skill.md), [maintain a plugin](../create-skill/references/maintain-plugin.md), [audit](../create-skill/references/audit.md), or [restructure or retire](../create-skill/references/restructure-or-retire-plugin.md). Use [authoring patterns](../create-skill/references/authoring-patterns.md) and [behavior alignment](../create-skill/references/behavior-alignment.md) as relevant. For source-backed adaptation use `skillkit:adapt-skill`; for independent behavior evaluation use `skillkit:evaluate-skill`.

Implement authorized changes, validate local references and repository checks, and assess behavioral regressions with suitable evidence. Report the outcome, checks run, and any unverified behavior.
