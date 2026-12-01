---
name: consolidate-plugin-skills
description: Review a plugin for overlapping jobs and migrate callers to the skills that should survive.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The task, source evidence, and whether to propose, verify, or apply changes.
skills:
  - skillkit:improve-skill
  - skillkit:evaluate-skill
---

{{request}}

Use `skillkit:improve-skill` to compare how the existing skills handle the same
real requests. Show which behavior to preserve, which route should own it,
and which callers must change. Keep the review read-only unless I ask you
to apply the migration.

Give `skillkit:evaluate-skill` the old request, the updated caller and one
nearby request that should still take a different route. If I asked only
for a recommendation, give me those cases and say they are unrun. If you
cannot isolate the replay, report the gap and verify the references you
can inspect.
