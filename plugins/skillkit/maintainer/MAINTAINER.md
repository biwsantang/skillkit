---
schema: plugin-maintainer/v1
lifecycle: active
provenance: adapted
reviewed: 2026-11-17
---

# Skillkit maintainer guide

This is package evidence, not a runtime skill route. Child skills must remain
self-contained when installed separately.

## Package boundary

Skillkit owns marketplace skill/plugin authoring, behavioral evaluation, source
adaptation and static agent-package review.

| Child | Distinct trigger and owner |
| --- | --- |
| `create-skill` | Create, audit, maintain, restructure, or retire a marketplace plugin or bundled skill. |
| `adapt-skill` | Adapt or upgrade a skill from upstream references while keeping provenance and safety. |
| `evaluate-skill` | Evaluate a named agent skill with isolated cases, trace evidence, and baseline comparison; do not silently edit it. |
| `review-security` | Static prepublish/preinstall trust review of an agent skill/plugin; no target execution. |

Package-owned surfaces are the Codex/Claude manifests, marketplace entries and
child membership. There are no package-level hooks, MCP servers, or shared
execution scripts. Each child owns its references, scripts, safety gates, and
maintainer evidence.

## Change and evaluation contract

For membership, identity, or manifest changes, check each affected child
description, Codex default prompt, both marketplace descriptions, the README, and
the child maintainer guide. Test a direct request and a natural-language request
for each changed route, plus an adjacent negative when discovery changes.
Run `skill-quality check`. Run `review-security` when scripts,
permissions, external execution, hooks/MCP, credentials, or source provenance
change.

## Origin and evidence status

This package was extracted from an organisation-internal marketplace and
generalised: organisation names, internal repository paths, brand assets and
the internal prompt-sharing skill were removed, and repository-specific
conventions now defer to the host repository's own guidance and policy.

Behavioral evaluations (`maintainer/evals/evals.json` in each child) were **not
re-run** after generalisation. Structural validation and the Python unit tests
pass; treat discovery and routing quality as unverified until the cases are run
with `evaluate-skill` against a fixed model and isolated fixtures.

## Runner suites and unrun cases

Each child skill has an executable `maintainer/evals/suite.json` (12 cases
across the four skills) with synthetic fixtures under `maintainer/evals/fixtures/`.
Fixture skills are stored as `SKILL.md.fixture`; restore them with
`evaluate-skill/scripts/materialize_fixtures.py` and run from the copy.
The suites passed schema validation and a no-model `--preflight-only` run.
No model has run them. The legacy `evals.json` files remain the review record.

Legacy cases with no runner suite entry (not run):

- create-skill 2 (needs the external agentskills.io page; default-deny network),
  6 and 7 (need live Jira, Figma and marketplace-wide access), 8 (needs a
  message-length grader that the built-in checks do not provide).
- evaluate-skill 2, 4 and 5 (need contaminated-run traces or activation
  evidence that file checks cannot assert).
- Negatives can only end `FAIL` or `INCONCLUSIVE`; inspect their traces by hand.

## Provenance and review

The design was informed by [OpenAI's skill authoring guide](https://developers.openai.com/plugins/build/skills),
the [Agent Skills specification](https://agentskills.io/specification),
[Anthropic's skill authoring guidance](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices),
[OpenAI's skill eval guide](https://developers.openai.com/blog/eval-skills), and
[Agent Skills' eval guide](https://agentskills.io/skill-creation/evaluating-skills).
Their concise-discovery, progressive-disclosure, and task-dependent prescription
principles were adapted to the dual-manifest and self-contained-child contracts.
No upstream skill body was copied. Review on material package change or source
refresh.
