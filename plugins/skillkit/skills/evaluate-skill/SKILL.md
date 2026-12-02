---
name: evaluate-skill
description: Use when evaluating an agent skill's discovery, task outcomes, or regressions with realistic prompts and evidence. Not for ordinary application tests alone.
license: Apache-2.0
compatibility: "Codex or Claude Code with Python 3.10+ for the optional CLI runner. Model runs require an authenticated agent and may incur charges."
---

# Evaluate an Agent Skill

For a reusable Agent Prompt, compare a realistic original request, the previous
prompt, and the revised prompt when that comparison helps, with equivalent
fixtures and available capabilities. Inspect task outcomes and the conversation;
use a real follow-up turn for interactive work, and test recovery, blockers or
missing capabilities when relevant. Package validity, capability resolution,
observed behavior, and security are separate results. Do not claim native prompt
discovery or skill invocation without runtime evidence. See the [prompt guidance](../create-skill/references/agent-prompts.md).

Choose the smallest evaluation that answers the user's question. Distinguish
what the agent produced, whether skill use was observed, how comparable runs
were, and what environment protections were actually verified.

| Change or question | Appropriate evidence |
| --- | --- |
| Typo, link or formatting | Structural checks and review |
| Normal skill behavior | A few realistic tasks in disposable fixtures; inspect actions and artifacts |
| Discovery or routing | Explicit and natural requests plus an adjacent negative in fresh sessions |
| Material behavior change | Compare the previous skill or no-skill baseline with the same task and fixture |
| Upstream parity or restoration | Trace pinned decision rules to fixtures and per-host evidence. Include cases a lossy port would mishandle |
| Untrusted skill or security claim | Independently establish the required isolation and use a security review |

For local or version-pinned execution see [tooling guidance](../../references/tooling.md).
The optional `skillkit eval` runner executes trusted cases in disposable local
fixtures. A disposable folder is not a security
boundary: do not run untrusted skills or high-risk operations unless appropriate
isolation has been independently established. Keep outputs outside the source
checkout, and never run mutating cases on production, a personal home, or the
canonical worktree. Use read-only access when the task permits it.

## Evaluation workflow

1. Name the question and inspect the skill, relevant references and existing
   evidence. Start with 2–3 realistic prompts and a negative when activation
   matters. Put reusable cases in the repository's configured authoring area.
2. Run a candidate in a fresh disposable fixture. Add a no-skill or previous
   version baseline only when a comparison answers the question. Keep the task,
   fixture, model and permissions comparable.
3. Inspect the actual trace and artifacts. Record task checks as PASS or FAIL;
   separately report observed skill selection, model and environment limitations.
   A read does not prove native selection, and an unobserved event does not
   prove absence. Report incomplete traces and failed execution as invalid.
4. When comparing, show observed outcomes even if selection, model identity,
   isolation or other evidence is insufficient for a causal conclusion. Do not
   call a single run a reliable improvement or claim unrun security checks passed.
   A parity claim for named hosts requires evidence for each applicable rule
   on each named host. Withhold the claim while any required cell is open.
5. For plugin or cross-plugin changes, test the relevant journey and a failure,
   interruption or missing-peer case when it matters. Retain a concise evidence
   summary and distinguish cases authored from runs actually inspected.

Use [evaluation-system.md](references/evaluation-system.md) for case format,
commands, and report semantics. Use [codex-runs.md](references/codex-runs.md)
for Codex trace limitations. For visual reporting use the plugin's
[visual design guide](../create-skill/references/visual-design.md) when it helps.
