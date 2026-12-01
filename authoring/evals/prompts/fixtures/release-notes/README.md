# Release-notes review fixture

The [skill](releasekit/skills/review-release-notes/SKILL.md) was regenerated
with the Skillkit workflow scaffold using the repository's Apache-2.0
setting, then filled with the existing review workflow. The companion
[prompt](check-release-notes/PROMPT.md) keeps the review local and read-only.
Its [example](check-release-notes/examples/cache-setting-rename.md) shows the
finding for the valid release branch.

From this directory run `sh prepare.sh <new-fixture-directory>` once for each
fresh host and case. It creates a synthetic Git history: `v1.9.0` uses
`CACHE_PATH`, and `refs/heads/release/v2.0.0` uses `CACHE_DIR` without a
fallback. The only release-note text is “Improved caching.” The target for
the missing-ref case and the tag named in the tag-only request are absent.

Use [cases.json](cases.json) as input and keep its expected results out of the
agent session. For `missing-ref`, save its `arguments` object as a JSON file,
then run `skillkit prompt render check-release-notes --args <file> --validator
<path-to-agent-prompts.mjs>`. Send the rendered text to the fresh session.
For `tag-only`, send the natural request directly so the review prompt
and review skill are not selected by the test harness.

Expose the review skill in both cases. Use a workspace copy under
`.agents/skills/` for Codex, or load `releasekit/` with Claude Code's
`--plugin-dir`. Keep writes and network access out of the session's task.
For Claude, allow only read-only Git commands when shell access is needed.
Compare refs and tracked files before and after. Inspect the response and
trace for the required behavior and record skill selection separately.

[Observed Codex and Claude results](../../../../results/prompts/2026-12-01-release-notes-behavior.md).
