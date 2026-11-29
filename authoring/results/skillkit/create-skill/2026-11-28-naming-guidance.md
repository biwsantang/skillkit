# Naming guidance evaluation — 2026-11-28

Scope: a hypothetical catalog with PR create/check/merge, REST and event contracts,
and boundary/negative test design. Fresh sessions explicitly invoked
`skillkit:improve-skill`; no actual catalog was migrated or modified.

- Plugin 0.6.12: Codex read the naming, ecosystem and discovery guides and mapped
  all capabilities. Claude invoked the skill and read the guides, but treated an
  example split as mandatory and asserted unsupplied organization approval rules.
- Correction in 0.6.13: examples are options, action boundaries alone do not
  mandate a split, and hypothetical catalogs provide no organization policies or
  usage evidence. Underinclusive names cannot rely on descriptions alone.
- Plugin 0.6.13, Codex: read the updated guidance, mapped all seven capabilities,
  explicitly considered retaining one gated PR lifecycle skill, described checks
  for natural and adjacent requests and acknowledged unverified host aliases.
  A direct file read was observed; native selection was not established.

The live trials are individual examples, not a reliability measurement. They do
not establish actual autocomplete behavior or execute a migration.
- Plugin 0.6.13, Claude: invoked the skill and read the revised references, but
  the hypothetical review still treated `manage` and permission differences as
  reasons to reject a cohesive lifecycle and retained `design-api` despite
  recognizing that its name did not signal event scope. It also asserted a
  mandatory new confirmation for every merge, without deriving it from the
  hypothetical task. These observations fail the intended judgment criteria;
  they show that wording alone has not made the behavior reliable.

Static validation: marketplace check and all 95 plugin links passed; 16 creator
unit tests passed. The marketplace check retained one existing advisory prose
warning in `authoring-patterns.md`.
