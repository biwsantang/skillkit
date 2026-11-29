# Evolve a Skill From Evidence

Use this reference for "self evolve skill", "improve from past runs",
"learn from sessions", repeated skill failures, or optimizer-assisted skill
improvement. Skill evolution means validation-gated edits to a skill artifact,
not autonomous mutation of canonical instructions. To remove instructions on evidence
instead of adding them, use [`justify-and-prune.md`](justify-and-prune.md).

## Core Rule

Dreaming, session review, and optimizer output can propose changes. Canonical
skills change only after evidence, bounded edits, review, validation,
and rollback are explicit.

## When It Fits

Use the evolution loop when:

- A skill has recurring tasks and realistic prompts.
- There is a current seed skill or baseline behavior to compare against.
- Failures are observable through tests, review comments, artifact quality, or
  user corrections.
- The expected behavior can be captured as eval prompts, fixtures, rubrics, or
  source-backed acceptance checks.

Stay in normal create/improve mode when the task is a one-time rewrite, a new
domain with no examples, or a vague quality preference without a scoring or
review surface.

## Evolution Workflow

1. Define the target skill, runtime, user prompts, expected outputs, and known
   failure modes.
2. Build or refresh a small task set in `authoring/evals/<plugin>/<skill>/evals.json` using
   [`plugin-skill-workflow/evaluation/lightweight-evals.md`](plugin-skill-workflow/evaluation/lightweight-evals.md).
   Keep diagnosis and validation prompts
   separate where examples permit; use a held-out prompt when enough examples
   exist. A narrow observed failure does not need a synthetic benchmark.
3. Run the current skill in a clean context as the baseline when execution is
   possible. Record what files it inspects, what it creates/updates, what it
   misses, and what validation it reports. If execution is unavailable, label
   a reasoned baseline as a hypothesis, not a measured result.
4. Propose bounded text edits. Prefer add/delete/replace changes tied to a
   specific failure, source invariant, discovery problem, or missing artifact.
5. Accept edits only when they improve the validation prompts without obvious
   regressions on adjacent negative prompts.
6. Record rejected edits when they explain a future trap.
7. Update provenance when the evolution used external research, prior internal
   sources, session-derived patterns, or SkillOpt-style methods.
8. Run repo validation and include a rollback path in PR notes or final output.

## SkillOpt-Inspired Boundary

SkillOpt-style optimization is useful evidence for the method: a frozen target
agent, scored trajectories, bounded edits, validation gates, rejected-edit
feedback, and a deployable skill artifact. Do not copy that into this repository as an
automatic updater.

For this repository, use this interpretation:

- Optimizer output is a candidate patch, not authority.
- `best_skill.md`-style artifacts must be reviewed before adoption.
- Held-out validation is preferred when there are enough examples.
- Session memory alone is not a dataset.
- Human review and rollback stay part of the release process.

## Minimum Evolution Artifact

For a serious skill-evolution change, create or update an eval plan with:

| Field | Requirement |
| --- | --- |
| Target skill | Plugin and skill path. |
| Baseline behavior | What the current skill does on representative prompts. |
| Failure mode | What must improve and why it matters. |
| Candidate edits | Bounded changes tied to the failure. |
| Validation prompts | Prompts that should pass after the edit. |
| Adjacent negatives | Prompts that should not regress or over-trigger. |
| Held-out prompt | Fresh prompt not used to design the edit, when available. |
| Rollback | How to revert if validation or review fails. |

## Red Flags

- A skill edits itself from raw session digests without source inspection.
- The same prompts are used to discover, select, and prove the change.
- Validation is described as "would run" instead of actual command/result or a
  clearly marked manual review.
- A change improves a demo prompt but loses source invariants, discovery
  boundaries, security posture, or plugin metadata alignment.
- Optimizer language is used to justify broad rewrites with no task set.
