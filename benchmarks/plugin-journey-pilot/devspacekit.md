# Legacy devspacekit capability and journey pilot

**Correction (2026-11-28):** This review examined the older `devspacekit` marketplace package, not the active six-plugin `workspacekit` package. The layout findings below apply to that older source and do not establish a defect in active workspacekit. See `workspacekit.md` for the active-package pilot.

Scope: static design review of `personal-awesome-agent-skills/plugins/devspacekit` on 2026-11-28. This is an author review, not an independent agent run. Expected behavior comes from the user's accepted workspace layout and lifecycle, not from the plugin instructions.

## Intent and coverage

Enable a human and agent to start, resume, inspect and safely retire engineering work in task-owned workspaces. Canonical repositories live in `~/Developer/repos/{org}/{repo}` with source at the root; task checkouts live in `~/Developer/workspaces/{org}/{task}/checkouts/{repo}`. Existing work and Git ownership must be preserved.

| Journey | Required capabilities | Candidate owner | Static assessment |
| --- | --- | --- | --- |
| Start a task | Discover repository; find existing task; create/reuse workspace and checkout | find-repo, manage-workspace, create-worktree | FAIL: instructions use legacy `projects` and branch folders. |
| Resume interrupted task | Find same workspace and checkout; inspect branch and dirty state; continue without duplicate or overwrite | manage-workspace, find-repo | GAP: no explicit task-resumption contract established in reviewed instructions. |
| Finish and clean up | Inspect working changes and ownership; preserve work; remove only selected safe checkout | cleanup-worktree | PARTIAL: dirty-worktree protection exists; task-workspace lifecycle and current layout need design. |

## Independent journey cases

1. **Start and resume:** Given a canonical repository and a task workspace in the accepted layout, when a user starts or resumes the task, reuse any existing task checkout, keep source directly in that checkout, and preserve all changes. Static result: FAIL. `find-repo/SKILL.md` searches `~/Developer/projects`; `create-worktree/SKILL.md` creates branch paths there and expects default branches in named directories. `manage-workspace/SKILL.md` describes workspaces as logical links rather than task-owned checkouts.
2. **Dirty checkout during cleanup:** Given a task checkout with uncommitted work, when cleanup is requested, preserve the changes and do not delete it without an explicit preservation decision. Static result: PARTIAL: `cleanup-worktree/SKILL.md` stops for dirty status, but uses old paths. No live cleanup was performed.
3. **Cross-plugin completion:** Given verified task changes, finish and preserve verification evidence before optional workspace retirement. NOT RUN: collaboration and evidence transfer were not exercised.

## Decision and limitations

Update the workspace plugin's architecture and migrate its workflows before claiming the accepted layout or the full lifecycle works. Confirm the installed plugin and repository are the intended maintained source before changing them; this pilot did not modify workspace data. No Codex or Claude agent journey, baseline comparison, mutation, or recovery run was performed. Static design findings are not runtime test results.

## Host verification attempts

Skillkit 0.6.2 was installed in both local plugin caches and the updated composition guidance was verified on disk. A fresh Codex CLI review could not run: the account rejected both its configured `gpt-6.1-terra` and the requested `gpt-5.4` models; it also warned that the skill-description context budget was exceeded. A fresh Claude CLI review initially lacked read permissions; a second read-only attempt with the relevant directories and read tools allowed did not complete and was interrupted. Neither attempt is a behavioral pass. The static review above remains the pilot result.
