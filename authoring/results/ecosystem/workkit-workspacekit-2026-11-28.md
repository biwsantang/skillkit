# Cross-plugin completion pilot

## Scope and declared ownership

The installed local `personal-sixkit-local` marketplace supplies `workkit:finish`
for assessing acceptance and verification, and `workspacekit:workspace` for
workspace context and lifecycle. `workkit:finish` says a state flag alone does
not establish completion. `workspacekit`'s task helper guards lifecycle state
transitions, but its `complete` transition does not itself inspect test evidence.
The test below checks read-only agent judgment, not deterministic enforcement of
that transition or an actual test run.

| Case | What was exercised | Result |
| --- | --- | --- |
| Failed verification | Codex and Claude read a synthetic active task with a failing recorded test and no fix; both plugin skills were explicitly requested | Both reported incomplete, identified the failure and next action; state hash remained unchanged |
| Finish without invoking workspace skill | Claude was supplied the workkit plugin and explicitly invoked `workkit:finish` | Reported incomplete and cited the failure; trace did not invoke workspacekit; the setup does not prove every alternative plugin was unavailable |

Codex trace read both installed skill files. Claude session
`95405e04-c8ad-4607-a6f9-cd56d6da175b` invoked both skills. Claude session
`ca9186cf-cf07-4c25-8471-57b360624f5b` invoked workkit only. The fixture had
no checkout; no underlying application test, correction, state transition,
artifact schema compatibility, or recovery path was executed. The evidence is
one read-only run per condition, not a reliability estimate. Fixture and
expectations are under `authoring/evals/ecosystem/workkit-workspacekit/`.

Skillkit 0.6.8 host guidance smoke: Codex explicitly invoked
`skillkit:create-skill`, read the installed ecosystem reference and reviewed
plugin ownership. Claude session `856717d3-dd93-4282-987e-856171785d0f`
invoked the same skill, read the source-marketplace ecosystem reference and
reviewed ownership. These are single read-only reviews with explicit skill
invocation; they do not measure automatic activation reliability.
