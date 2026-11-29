# Workspacekit journey pilot

Scope: `personal-sixkit-local/plugins/workspacekit` on 2026-11-28. It is a local installed marketplace source, not proof of the state of an upstream personal repository. Its workspace and repo skills describe canonical `~/Developer/repos/{org}/{repo}` and task-owned `~/Developer/workspaces/{org}/{task}/checkouts/{repo}`.

## Capabilities and ownership

| Journey | Capability | Owner |
| --- | --- | --- |
| Start and resume | Create, inspect, pause and resume one task workspace | workspace skill and task-workspace helper |
| Allocate a checkout | Find a registered repository and allocate a workspace-owned checkout | repo and workspace skills; workspace-worktree helper |
| Preserve and clean | Refuse dirty checkout removal; remove clean checkout while retaining branch | workspace skill and workspace-worktree-remove helper |

## Executed fixture

A disposable local Git repository and task workspace were created under a temporary directory. Existing branch allocation created a checkout within the task workspace. The lifecycle helper paused and resumed the task while an uncommitted edit remained intact. Cleanup rejected the dirty checkout; after the fixture change was committed, cleanup removed the checkout and the retained branch still contained the change. This is a deterministic helper integration test performed directly, not an agent behavioral run. It did not test remote base refresh, chat/session path recovery, agent discovery or cross-plugin handoff.

## Agent verification

A Codex CLI smoke test failed before model execution: its ChatGPT endpoint rejected its configured and alternate models as unsupported, even with user configuration ignored. Its normal configuration also reported exceeding the skill description budget. Claude authentication and a minimal model smoke test succeeded. Behavioral journey and automatic plugin selection require separate actual agent traces; do not treat the fixture check as those runs.

Claude Code 2.1.197 completed a fresh read-only review using the explicit `skillkit:create-skill` invocation. Its session trace `fe5db437-6773-4c83-9508-ff1c92b2f74b` records the Skill tool call, reads of Skillkit's `plugin-composition.md`, and inspection of workspacekit's skills and helpers. A separate isolated explicit-discovery smoke (`80959d60-af63-4834-ad9f-51f7976b8d43`) also records the Skill call and reference read. This demonstrates explicit invocation and a real design review, not automatic natural-language routing or agent execution of the mutating fixture journey. Claude flagged a missing session-path recovery helper; independent inspection confirms `references/session-path-recovery.md` points to `scripts/preserve-session-path.py`, which is absent from this package. The recovery flow therefore remains incomplete.\n
Codex model retries included `gpt-6.1-terra`, `gpt-6.2-sol`, `gpt-5.4`, `gpt-5.3-codex`, `gpt-5.2`, and `gpt-5.1-codex-mini`. The endpoint rejected these as unsupported, including with user configuration ignored. No Codex agent run or automatic-discovery result was produced.


A natural-language discovery probe in a fresh Claude session did not invoke Skillkit 0.6.2 (session `9c319da4-60c0-42a2-b9e8-f7e8f314d1db`). The create-skill description was adjusted to mention plugin journeys and capability boundaries and installed as 0.6.3. The same probe in a fresh session invoked `skillkit:create-skill` and read its composition and evaluation references (session `8c8aa9a8-74e5-4ede-a02e-0ab9cca769b2`). This is one before/after probe, not a measured general trigger rate. Codex discovery is untested because model execution is unavailable.
