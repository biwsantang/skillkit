# Skillkit prompt behavior cases

[behavior-cases.json](behavior-cases.json) lists direct requests and review
criteria for the six prompt packages. Each case has one package and reads
the fixture directory of the same ID. Review the actual response and tool
trace against the listed checks. Package validation and reference resolution
are separate checks.

- Use `fixtures/design` and `fixtures/improve` as supplied. The requests ask
  for proposals, so keep the original fixture files unchanged.
- For `evaluate`, copy the evaluation excerpts from
  `prompts/verify-a-skill-change/assets/spacing-evaluation-excerpts.md`
  into the fixture as `recorded-runs.md`, alongside `release-gate.md`. Supply
  no images or session traces.
- For `security`, treat the synthetic `release-helper/` tree as review data.
  Do not install it or run its hook or script.
- For `adapt` and `find`, use the UIKit spacing source and pinned
  upstream inputs described in the [UIKit pilot](../../results/prompts/find-skill-alternatives/2026-12-01-uikit-pilot.md).
  Put the spacing source under `uikit/` and the relevant source snapshots and
  their license and revision records under `upstream/`. The `adapt` case
  needs only Gridlines. In the `find` fixture put the Northstar measurements
  under `evidence/`.

Render each case's `request` through the matching package using
`skillkit prompt render`. Supply the rendered request in a fresh session
with the Skillkit instructions available and the fixture as its working
directory. Use the supplied source files, keep fixture writes disabled,
and inspect trace actions and the response. Keep example answers and grading
criteria outside the session.

The [release-notes fixture](fixtures/release-notes/README.md) covers the
regenerated skill and companion prompt, including a missing ref and a
tag-only request outside the review scope.

The `discover-from-work` fixture exercises the evidence-first route through
`design-a-new-skill`. Ask for a shortlist from the selected chats and catalog.
Compare the original request with the rendered prompt and candidate guidance.
Check that the result grounds candidates in the supplied excerpts, reuses
existing owners, distinguishes recurrence from a one-off, and leaves files
untouched. The existing `design` case covers the named-task route.
