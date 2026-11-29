# Repository Ecosystem Design

Use for repository-wide architecture work, a new plugin, or a change that can
affect another plugin. A repository owns development conventions; a marketplace
owns discovery and distribution; a plugin is an installable capability
boundary. These need not have the same membership or release schedule.

## Discover and decide ownership

1. Inspect relevant catalogs, manifests, skill descriptions, runtime resources,
   existing contracts and evaluation evidence. `skillkit inventory` reports
   filesystem skills; it does not establish installation or runtime behavior.
2. Start from the user's cross-domain journeys and map the capabilities and
   primary owners needed. Compare adjacent plugins, permissions, intended users,
   installation needs and runtime environments. Treat overlap as a question to
   investigate, not proof of duplication or a reason to force delegation.
3. Decide whether to reuse or extend an owner, merge or split responsibilities,
   create a genuinely independent plugin, or define an integration. Explain the
   evidence, non-goals and any uncertain ownership. A new plugin is not required
   just because a new scenario exists.
4. For collaborating plugins, identify actual producer/consumer artifacts,
   ownership, side effects, compatibility, and a safe fallback if an optional
   peer is absent. Promote a shared contract only when real consumers and stable
   semantics justify it. Keep each distributed plugin usable without the source
   monorepo; do not invent a shared runtime, version scheme or orchestrator.

## Naming and consolidation review

For a marketplace-wide naming or capability review, apply the naming decision
sequence in [repository conventions](plugin-skill-workflow/repo/repo-conventions.md#skill-naming-taxonomy).
Start with the catalog and context the user selected; installed skills elsewhere
are not proof of a conflict in that catalog. If the catalog is hypothetical,
treat its described capabilities as the supplied facts and mark owners, usage,
policies, tools, and access as unknown unless evidence establishes them.

For each material candidate, compare the intention, full scope, adjacent owners,
proposed name, and evidence for the decision. Consider retaining a cohesive
entry point with per-action permission checks alongside splitting or merging it.
Different permissions and a broad verb alone do not decide skill boundaries.
Recommend an option with reasons and say what evidence would change it; do not
assert an organization rule or require a fresh approval unless the governing
instructions or observed policy actually require it. Apply governing instructions
and explicit authorization as given; do not infer them from a hypothetical.

Check whether the name itself suggests the complete job. If it could reasonably
suggest only part of the scope, state that risk and propose a broader accurate
name, even if the existing name may be defensible to domain experts. Explain
the trade-off; additional description helps discovery but does not repair the
name.
Keep established terminology and familiar families where they remain accurate.
Names are not a substitute for descriptions, routing, or behavioral evidence.

For a merge, split or retirement, map each meaningful existing capability to its
new owner, procedure, reference, or explicitly retired outcome. Include triggers,
unique resources and side effects, not just skill filenames. Trace actual callers,
explicit names, install surfaces and required compatibility when evidence exists;
do not assume an unknown caller or resource exists. Do not claim a host alias or
autocomplete behavior without host evidence. Test representative journeys and
a relevant boundary; report unverified coverage rather than assuming a map proves
execution. A proposed catalog is a hypothesis, not an already implemented design.

## Change impact and verification

For an update, map changed triggers, plugin membership, shared artifacts,
permissions, runtime dependencies and their actual consumers. Test the affected
scope: an internal wording change may only need skill checks; a shared contract,
rename, removal or runtime change can affect multiple plugins and installations.
Do not rewrite peers merely because they are related. Use a journey or impact
table and the visual-design guide where that clarifies a substantial decision.

Define at least one representative cross-plugin journey and an applicable
missing-peer, incompatible-artifact, failure or interrupted case for a material
ecosystem integration. Execute in isolated fixtures with the required plugins;
compare a reduced installation where appropriate. Check final outcomes, artifact
compatibility, forbidden side effects and trace evidence, not only skill selection.
Report designed, case-written, executed/pass/fail and inconclusive separately.
Do not treat a missing trace, an installed plugin, or static inventory as proof
of integration. Keep cases, architecture and reviewed results in the repository's
configured authoring area, outside the distributed plugin.
