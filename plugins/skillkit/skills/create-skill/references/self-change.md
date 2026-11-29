# Change `create-skill`

Use this guide only when changing this creator skill or its runtime references.

1. Start with [`audit.md`](audit.md). Record the current runtime path, touched
   files, and whether the request is audit-only or includes a bounded fix.
2. Read the relevant sections of `authoring/docs/<plugin>/<skill>.md`: Change Impact
   Map, the matching Discovery Contract or Evaluation Plan row, and Provenance
   when source basis changes. Do not load the entire maintainer guide by
   default.
3. Read `authoring/results/<plugin>/<skill>/source-extraction.md` only when the
   change alters retained source behavior, provenance, or source-placement
   rules.
4. Follow the task guide that matches the actual change.

| Change | Also read |
| --- | --- |
| Skill-specific runtime wording, safety, route, or reference shape | [`maintain-skill.md`](maintain-skill.md) |
| Plugin package, scaffold, manifest, or shared runtime behavior | [`maintain-plugin.md`](maintain-plugin.md) |
| Source-derived behavior or upstream adaptation | [`source-backed.md`](source-backed.md) |
| Fixing recurring observed failures | [`evolution.md`](evolution.md) |

Update discovery, evaluation, and provenance evidence with the runtime change.
Run repository validation; use `review-security` when the change adds or changes
scripts, hooks, MCP, permissions, external execution, credentials, provenance,
or external sources.
