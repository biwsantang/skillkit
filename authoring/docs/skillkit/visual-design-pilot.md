# Skillkit visual design pilot

This is a review of the declared composition and authored cases, not evidence
that a host executes the declared workflows. Sources: `authoring/specs/skillkit/composition.json`
and `authoring/evals/skillkit/composition.json`. The generated Mermaid and
step-table view is available by running `render_workflow.py` on that composition.

## Capability ownership

| User outcome | Primary owner | Conditional support |
| --- | --- | --- |
| Create or change a skill | create-skill | evaluate-skill for isolated runs; review-security for risky changes |
| Adapt an upstream source | adapt-skill | evaluate-skill when independent evaluation is wanted; review-security |
| Improve an existing skill | improve-skill | evaluate-skill for isolated behavior evaluation; review-security for security-sensitive changes |

The three rows summarize declared workflows, not host routing or observed runs.
The diagram generated from the composition shows the same ownership and handoffs.

## Journey and coverage

| Journey or condition | Designed | Case written | Verified by this pilot |
| --- | --- | --- | --- |
| Create a skill end to end | Declared | `author-skill-end-to-end` | Not run |
| Conditional independent evaluation | Declared | `author-skill-runs-evaluate`, `author-skill-skipped-evaluate` | Not run |
| Adapt upstream end to end | Declared | `adapt-source-end-to-end` | Not run |
| Improve an existing skill end to end | Declared | `improve-skill-end-to-end` (added after the pilot found a gap) | Not run |

The first review found no improvement journey case, so the authored case above was added. It has not been run and is not proof the workflow works.
The graph makes the optional support and its conditions visible; the table
makes the absent case easier to identify. A separate agent evaluation is needed
to verify selection, handoffs, and outcomes. No behavioral score is inferred.

A fresh Codex review also identified that `adapt-source-order` expected a retry limit although the declared adapt workflow has no retry. The case was corrected to match the declared dependency order. Dedicated improve-workflow run/skip cases remain a coverage gap; no execution result was supplied.

## Host checks

- Codex CLI 0.172.0 read the installed 0.6.5 visual reference and produced a journey and coverage table, correctly reporting that no execution results were supplied. It identified the adapt retry mismatch above. The reference was explicitly named; this was not an automatic routing test.
- Claude Code 2.1.197 invoked `skillkit:create-skill` for the review and produced an evidence-labeled coverage table. Its trace did not show the new visual reference being read for that review. A second request explicitly naming `visual-design.md` caused it to read the source-marketplace reference and use a before/after table with proposed/not-written labels. This is not proof that the reference loads automatically.
- These were read-only, single-run checks without a baseline. They are not proof of general trigger reliability, plugin journey execution, or measured evaluation coverage.
