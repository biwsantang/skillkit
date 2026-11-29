# Maintain a Plugin Package

Use this guide for package-wide changes: manifests, shared assets, hooks, MCP
configuration, installer behavior, package metadata, child-skill membership,
or lifecycle. A package change must preserve the complete plugin runtime and make optional
peer-skill handoffs safe when a peer route is unavailable.

## Scope and Impact

1. Read the plugin `authoring/docs/<plugin>/index.md` and every affected child skill
   maintainer guide.
2. Inventory affected manifests, marketplaces, shared runtime surfaces,
   assets, hooks, MCP configuration, and child skills.
3. State the compatibility impact: what existing invocation, installation,
   permission, output, or child-skill behavior changes, remains compatible, or
   requires migration.
4. When the change affects capabilities, journeys, shared contracts, skill
   membership, or handoffs, map the affected journeys and owners and read [`plugin-composition.md`](plugin-composition.md).
5. Keep task-specific instructions in the affected child skills. The plugin
   guide owns only shared package behavior, ownership, lifecycle, and evidence.

## Change and Prove

Update both platform manifests when common package identity or behavior
changes. Update marketplace listings, README discovery, and prompt-library
routes only when the public surface changes. Do not manually bump plugin
versions in a normal feature PR.

For each affected skill, run the relevant `authoring/evals/<plugin>/<skill>/evals.json` cases with a clean
baseline comparison or record why its behavior is unaffected. Follow
[`plugin-skill-workflow/evaluation/lightweight-evals.md`](plugin-skill-workflow/evaluation/lightweight-evals.md)
for material behavior changes.
For material changes to plugin journeys or composition, run the journey and
recovery cases in the composition guide, or report them as unrun with reasons.
For hooks, MCP, installations, state, external execution, or permissions, run
`review-security` and targeted smoke checks. Include refusal/approval and
no-op/rollback cases for external-write behavior.

Update package-level evidence with the hypothesis, baseline, affected child
skills, result, decision, and exact reviewed commit. Run
`skillkit check` (or the repository's equivalent gate); run the
repository's hook validation for hook-bearing packages.
