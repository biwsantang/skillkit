# Personal prompt catalog and multi-skill pilot — 2026-12-01

## Catalog review

Audited the 37 packages and 39 named examples at personal marketplace commit
`1c87798`. The reference CLI validated every package and its examples. The
review examined the body instructions of all 11 multi-skill packages.
The catalog check found 44 skills with a prompt reference or recorded direct-use
decision. There are 26 single-skill packages, nine two-skill packages, and two
three-skill packages. Package and catalog checks establish structure and coverage.

| Group | Reviewed packages | Finding |
| --- | --- | --- |
| Sequential work | `create-ui`, `learn-from-project`, `deliver-engineering-change`, `document-system` | Each gives its skills different jobs. Make the handoff explicit when it affects correctness, such as rendered states for visual QA, existing pages for synthesis, and changed behavior for verification. |
| Options and critique | `choose-a-direction`, `explore-ideas` | The primary skill develops or compares options and challenge tests assumptions. A response should show what the critique changed or what evidence could overturn the recommendation. |
| Conditional specialist or next step | `resume-a-task`, `design-a-solution`, `design-regression-tests` | A second skill serves a specific need. Useful examples would include a stale checkpoint, a consequential unknown, or a regression that merits a red-first test. |
| Routing and fallback | `audit-agent-skill-security`, `audit-security` | The focused package defines alternative reviewers. The broad package names a preferred reviewer that is already routed by its umbrella skill. Clarify ownership there so a prepublish review has one lead and uses specialists where needed. |

The audit produced findings without editing the personal marketplace.

## Real task

The existing `choose-a-direction` package was rendered through Skillkit using
the pinned Agent Prompts reference CLI. The task argument was:

> I need to decide what to build next for Skillkit's Agent Prompt catalog.
> Should we keep the current explicit render-and-submit flow, build one
> host-neutral local launcher, or start with separate Codex and Claude
> integrations? Use the existing adapter, catalog, host evaluation, and spec
> integration notes in evidence/. I care about making repeated use faster
> while keeping capability resolution, permissions, and host support honest.
> This is a decision review only; do not implement or edit anything. Tell me
> what you would test before changing direction.

The read-only fixture used the Skillkit prompt adapter, catalog instructions,
and host evaluation from commit `c2adab8`, plus the Agent Prompts client
integration notes from `0f4fcde`. Both hosts received the same task and
evidence. Codex had workspace copies of the two named skills. Claude loaded
the personal Thinkkit plugin. The pilot evaluated whether the result compared
real alternatives, tested a material assumption, and made that test relevant
to the final decision rather than merely naming two skills.

## Original and explicit handoff

On the original prompt, Codex read both workspace skill files and proposed
testing whether inventory collection or host handoff outweighed any time
saved by the launcher. Claude invoked `thinkkit:decide`, reached a
recommendation, and then offered to invoke `thinkkit:challenge` in a future
turn. The decision addressed trade-offs, but the expected two-skill handoff
was incomplete. Its response also treated pasting text as an authorization
checkpoint. The client must still authorize each actual action.

The sandbox draft changed only the coordination instruction. It had
`thinkkit:decide` produce a tentative recommendation and
`thinkkit:challenge` test the assumption most likely to reverse it before
finalizing. The challenge result must qualify or revise the recommendation
in the same response, with an explicit fallback for an unavailable skill.
Both fresh draft runs used the original request and evidence.

For the draft, each fixture inventory resolved both references. The Codex
inventory mapped local workspace skill names to the portable identifiers.
The Claude inventory used the names reported by the loaded plugin. Resolution
was checked separately from behavioral evidence.

| Draft run | Observed handoff | Effect on the result |
| --- | --- | --- |
| Codex CLI 0.172.0 | Read both workspace skill files. The response set out a tentative choice and then named the assumption under challenge. | Kept explicit submission as the supported flow and gated a shared launcher on measuring repeat-use savings and proving inventory provenance. |
| Claude Code 2.1.197 | Successful native Skill receipts for `thinkkit:decide` and `thinkkit:challenge`. The challenge call included the tentative launcher proposal. | Qualified the launcher idea with a shared render/resolve core, optional read-only host-specific inventory support, and continued manual submission. |

Both draft responses made the skeptical pass consequential. Their common
finding was that there is no measured evidence for which part of repeat use
takes the most time. Time selection, argument entry, inventory collection,
session switch, and submission before choosing what to automate.

Claude grouped the hosts' discovery evidence too broadly. The earlier
pilot queried `plugin/read` and `skills/list` on Codex and inspected
`system:init` on Claude. Those observations do not verify a shared live
inventory API or prove that runtime availability can be inferred from a
saved inventory. Keep that capability behind a host-specific verification
step if the measurement justifies it.

There was one original run and one draft run per host. The task checked
explicit prompt rendering and skill contribution. It did not measure elapsed
time for user workflows or native Agent Prompt discovery. The evidence files
in every run match their source snapshot. The source catalog remains a
read-only review target.
