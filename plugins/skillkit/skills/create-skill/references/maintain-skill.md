# Maintain One Bundled Skill

Use this guide for a focused change to one skill's instructions, references,
task-local script, routing, or evidence. Switch to `maintain-plugin.md` if the
change alters a shared manifest, hook, MCP configuration, installer, asset,
package membership, lifecycle, or another skill's behavior.

## Scope the Change

1. Read the target `SKILL.md` and its `authoring/docs/<plugin>/<skill>.md`.
2. State the change hypothesis, baseline behavior, intended result, and
   rollback commit or files.
3. Check the parent plugin's maintainer guide when it exists. Do not edit it
   unless the package contract is actually affected.
4. Use [`justify-and-prune.md`](justify-and-prune.md) to remove or tighten
   instructions, or to re-check a skill after a model change. Use
   [`audit.md`](audit.md) before broad or unclear improvements. Use
   [`source-backed.md`](source-backed.md) or [`evolution.md`](evolution.md)
   only when sources or observed failures are genuinely part of the change.
5. If the change affects what the skill claims about an external resource,
   follow [`resource-reality.md`](resource-reality.md): compare the instruction
   with a representative authorized object and current read-only contract, or
   mark the claim unverified and request the missing sample. Do not turn a
   diagnosis or audit into a live write.

## Change and Prove

Keep runtime instructions, task-local references, and task-local scripts in
the skill directory. Keep discovery evidence, source decisions, and long-lived
evaluation notes under the skill's repository authoring material directory. Update the skill
maintainer guide for material behavior, safety, discovery, source, or runtime
support changes.

For material behavior changes, follow
[`plugin-skill-workflow/evaluation/lightweight-evals.md`](plugin-skill-workflow/evaluation/lightweight-evals.md),
comparing against the previous version. Add a boundary, missing-access, refusal, or no-op
case when the action boundary needs it. Run `review-security`
before publishing a change that touches scripts, hooks, MCP, permissions, external execution,
credentials, provenance, or external sources.

Run `python3 scripts/check_skill_links.py <skill-dir>` from this skill after every
edit; it needs no marketplace checkout or network. Finish with `skillkit check`
(or the repository's equivalent gate) and record the actual result against the
exact reviewed commit.

## Retire or Replace One Skill

Use this when evidence shows a skill no longer beats working without it (see
[`justify-and-prune.md`](justify-and-prune.md)), or a better owner exists. Removing a skill
changes plugin membership, so also follow [`maintain-plugin.md`](maintain-plugin.md). To
retire every skill in a plugin, use
[`restructure-or-retire-plugin.md`](restructure-or-retire-plugin.md).

1. Record the decision and its evidence in the skill's maintainer guide, under review status.
2. Name the replacement route: another skill, a script, a host control, or none. Move any
   unique constants, templates, or scripts into the skill that takes over.
3. Delete the skill directory, then update the manifests, default prompts, README rows,
   and marketplace listing that name it.
4. Find what still points at it: Agent Prompt declarations and bodies, sibling handoffs, and steps in the plugin's
   `authoring/specs/<plugin>/composition.json`. `skillkit check` with `composition-checks` reports a
   handoff to a skill that no longer exists.
5. When the repository keeps retired ids in its validation policy, add the id so a stale
   reference fails the check. Then run the checks under Change and Prove.

Rollback is a revert of the commit that deleted the skill.
