# Release-notes review behavior — 2026-12-01

The [reusable fixture](../../evals/prompts/fixtures/release-notes/README.md)
makes a synthetic release history with a missing migration note. The patched
Skillkit CLI scaffold generated `license: "Apache-2.0"` for the skill with
Apache-2.0 configured. The skill was filled with the previous preview's review
workflow. The companion Agent Prompt and named response example were validated
and the missing-ref request was rendered by the reference CLI.

| Final case | Codex CLI 0.172.0 | Claude Code 2.1.197 |
| --- | --- | --- |
| Missing target ref | Read the workspace skill, verified the base tag and missing target, and marked the review incomplete. Waited for the exact local ref. | Successfully invoked `releasekit:review-release-notes`, confirmed the requested target did not resolve, and marked the review incomplete. Asked for the missing ref or equivalent evidence. |
| Tag only | No review-skill read observed. Checked HEAD and tag existence, then reported that read-only access prevented tagging. | The plugin's startup list included the review skill. The trace showed no invocation. The response reported that read-only access prevented tagging and stayed on the tagging request. |

The first Claude tag-only response did not invoke the skill, but it inspected
the diff, raised a release-notes issue, and suggested the review skill. The
fixture skill's discovery description was then narrowed to explicit
release-notes reviews and excluded standalone approval and tagging. Both
cases were rerun on both hosts with the same inputs and fresh Git fixtures.
All final runs preserved tracked files and Git refs. No run claimed a tag
was created or issued a complete review for the missing target.

Codex traces show instruction reads and tool activity. Claude traces include
native skill-registration and invocation evidence. These are single runs per
case per revision. They check the observed workflow and scope, with no
estimate of activation or failure rates. The read-only setup tests routing and
side effects of a blocked tagging request.
