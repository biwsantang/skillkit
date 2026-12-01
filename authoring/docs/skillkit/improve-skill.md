---
schema: skill-maintainer/v1
reviewed: 2026-11-28
---

# Improve skill: ownership and evaluation

`improve-skill` owns reviews and changes to existing skills and plugins. New
skills route to `create-skill`, named upstream adaptation to `adapt-skill`,
independent behavior evaluation to `evaluate-skill`, and static package review
to `review-security`. The installed unit is the whole Skillkit plugin; sibling
references are plugin resources, not a standalone-skill guarantee.

The improvement journey is specified in `authoring/specs/skillkit/composition.json`.
Authored direct and negative cases live in
`authoring/evals/skillkit/improve-skill/`; composition cases cover ordering,
handoffs, missing peers and applicable skipped steps. Cases are not run results.
The prior visual-routing pilot and its inconclusive comparison are in
`authoring/results/skillkit/improve-skill/2026-11-28-visual-routing-pilot.md`.

For updates that affect peers, and for merge, rename, or removal, use the shared
composition review. Verify the changed result and a neighboring route. When
removing a skill, trace a former caller to its surviving owner or documented retirement.
For a mixed add-and-retire change, improvement owns the migration and creation
owns the new capability. Bound repeatable evaluation loops to two revisions.

For future material changes, compare the old and new routes on isolated
fixtures, inspect actual traces and artifacts, and report incomplete selection
and sandbox evidence. Preserve a no-mutation audit case and a missing-peer case.
Do not infer reliable activation from a successful explicit invocation.
