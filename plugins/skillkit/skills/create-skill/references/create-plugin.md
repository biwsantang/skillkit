# Create a Plugin Package

Use this guide when the request needs a new marketplace package, a shared
integration, package-level hooks or MCP configuration, or a coherent new
family of skills. Do not create a plugin merely because one skill has several
references; first prove that no existing plugin is the closer owner.

Read [ecosystem design](ecosystem-design.md) before deciding whether a new plugin
is the right owner, including its cross-plugin boundaries and affected journeys.

## Discover Before Scaffolding

1. Work in a feature, fix, or chore worktree and confirm the repository root,
   branch, and clean/dirty status.
2. Search existing plugins, plugin migration routes, manifests, marketplace
   entries, README rows, and sibling capabilities. Record why the closest
   existing package cannot own this work.
3. Classify the package: `bundle`, `router`, `hook-bearing`, `integration`,
   `stateful`, or `security-sensitive`. A package may have more than one
   characteristic; use the highest-risk characteristic for review and eval.
4. Define the package contract: its user outcome, bundled-skill boundary,
   shared runtime surfaces, external systems, permission boundary, and what it
   must not own.
5. Before choosing skills, identify representative user journeys, map each to
   required capabilities and an owner, and identify shared artifacts and
   invariants. Include interruption and recovery when relevant. Record this
   compactly in the package maintainer evidence; use a matrix when it clarifies
   coverage. An uncovered journey, overlapping ownership, or unused capability
   is a review signal, not proof that another skill is needed. See
   [`plugin-composition.md`](plugin-composition.md).
6. Run the preflight in [`behavior-alignment.md`](behavior-alignment.md) for each child
   skill before scaffolding: discover, check a skill is the right fix, write the
   contract, get agreement.

Read [`plugin-skill-workflow/repo/repo-conventions.md`](plugin-skill-workflow/repo/repo-conventions.md)
for the concrete repository shape and marketplace requirements. Read
[`plugin-skill-workflow/discovery/discovery-audit.md`](plugin-skill-workflow/discovery/discovery-audit.md)
when public discovery or overlap is uncertain.

## Build the Package Contract

Create both platform manifests and keep their common identity aligned. Add the
plugin to both marketplaces and the README only after the package name,
description, and ownership boundary are settled. Create the package-level
`authoring/docs/<plugin>/index.md` before opening a PR; it records shared runtime,
ownership, lifecycle, source basis, and package-level evaluation without
duplicating each child skill's task guidance.

For a package with two or more skills, divide the work with
[`plugin-composition.md`](plugin-composition.md): capability boundaries, who owns the
whole job, and how skills hand off.

Add a child skill when the package exposes an agent-facing workflow. Each
child skill must remain self-contained: its `SKILL.md` may route only to files
inside its own directory. Package-level hooks, MCP configuration, installers,
or assets do not substitute for a focused child skill.

Use the scaffold helper only after this design is agreed:

```bash
python3 plugins/skillkit/skills/create-skill/scripts/plugin_skills_scaffold.py plugin <plugin-name> --description "<description>" --default-prompt "<concrete starting action>" --capability Read
```

Add `--dry-run` to inspect the exact local paths before writing. The `plugin`
command already creates the package maintainer guide. Supply a concrete
`--default-prompt` and the package's actual `--capability` values when
scaffolding; do not publish the placeholders. The helper does not decide package
ownership, update marketplace catalogs, or replace the discovery and review
steps above.

## Finish

Design and run at least one representative end-to-end plugin journey against an
independent expected outcome, including an applicable failure or recovery case.
Record actual evidence and distinguish unrun or inconclusive cases; a set of
passing individual skills is not a plugin journey pass. Test a direct package-creation prompt, a natural-language ownership prompt,
and an adjacent prompt that should route to an existing package. For packages
with hooks, MCP, scripts, permissions, external execution, credentials, or
state, run `review-security` and the relevant targeted smoke checks. Run
`scripts/check_skill_links.py <plugin-dir>` on every skill you scaffolded. Always run
`skillkit check` (or the repository's equivalent gate); hook-bearing
packages also run the repository's hook validation.
