---
provenance: adapted
reviewed: 2026-09-24
---

# Maintainer Guide

> Maintainer-only evidence. Do not route this file from `SKILL.md`.

## Purpose and Boundaries

- Skill: `skillkit/evaluate-skill`.
- Owns behavioral evaluation of a named agent skill: cases, isolated runs,
  traces, grades, and baseline comparison.
- Does not own general app test execution, authoring a new skill, or canonical
  skill edits merely because an eval fails. `create-skill` owns the
  latter authoring route.

## Change Impact Map

| Change | Update | Validate |
| --- | --- | --- |
| Trigger or ownership | Discovery Contract, plugin metadata, README | Explicit, natural, and adjacent-negative prompts |
| Run or grading behavior | Evaluation Plan and runtime reference | Safe scratch run, trace inspection, result review |
| Source basis or CLI behavior | Provenance and Codex run reference | Source/CLI recheck and repository validation |

## Discovery Contract

- Direct: “Evaluate this skill against the previous version.”
- Natural: “Can we tell whether this skill actually triggers and helps?”
- Implicit: “The skill passes lint but misses the required approval step; give
  me repeatable evidence of the regression.”
- Adjacent negative: “Create a new skill for our API reviews” belongs to skill
  authoring; “run the API test suite” belongs to application testing.
- Runtime proof: `SKILL.md` plus `references/codex-runs.md` for Codex runs.

## Evaluation Plan

Cases live in `maintainer/evals/evals.json`. First compare isolated with-skill
and no-skill or previous-version runs; then add objective assertions after
seeing outputs. Check trigger, outcome, process, and efficiency only where
material. Review outputs and trace evidence; distinguish unrun cases from
graded cases. This revision adds cases but does not claim behavioral scores.
Rollback by reverting the new skill and its package discovery changes.

The [parity audit fixture](../../evals/skillkit/evaluate-skill/suite.json)
checks that a tester withholds a release decision based on a single happy path.
The plan must cover absent tracking, partially unreadable tracking, removal
baseline recovery, and unchanged files on both hosts. The prompt asks the
tester to plan these cases without running them.

The source-adaptation follow-up adds a case for contaminated baselines and
incomplete motion sampling. That case is authored but has not been run as a
standalone evaluator comparison. The new `adapt-skill` synthetic comparison
is evidence about the adaptation route, not a graded evaluator run.

## Provenance

### Sources

- [OpenAI, “Testing Agent Skills Systematically with Evals”](https://developers.openai.com/blog/eval-skills), published 2026-01-22, retrieved 2026-09-24, HTML `content-hash: sha256:fd5c6316e9c5358975064c822df3f356dc039b58b716174d8ff259421327634d`.
- [Agent Skills, “Evaluating skill output quality”](https://agentskills.io/skill-creation/evaluating-skills), retrieved 2026-09-24, HTML `content-hash: sha256:f633e252b2cb2bbcb0f10219011dd18e568d0c8384b8330d05615047a1e19808`.

The 2026-11-20 contract-evals revision adds `scripts/contract_to_evals.py` (behavior-contract scenarios to review-required draft cases) and `scripts/compare_reports.py` (offline regression check of runner reports), with unit tests in `maintainer/tests/test_contract_and_compare.py`. Neither runs an agent or a model. The regression check is not wired into CI: producing a report needs a sandbox and billed model runs, so maintainers run it against the previous release's report.

The 2026-11-20 contract-preview revision adds `scripts/render_contract.py` (a behavior contract to one Markdown page with a Mermaid map and a scenario table), tested in `maintainer/tests/test_render_contract.py`. It renders only what the contract states and lists gaps. It has not been tried on a contract written during a real skill request.

The 2026-11-20 composition-contract revision adds `scripts/render_workflow.py` (a plugin's `maintainer/composition.json` to one Markdown page), tested in `maintainer/tests/test_render_workflow.py`. It renders what the file declares and does not validate it; `skill-quality check` does. It has not been used to review a real workflow change.

The 2026-11-20 composition-evals revision adds `scripts/composition_to_evals.py` (a plugin's composition file to draft composition cases), tested in `maintainer/tests/test_composition_to_evals.py`. It documents what the runner cannot grade for composition: unordered Claude-only selection, no proof of absence, and peers installed in both conditions. It does not change the runner. See `docs/adr/0012-composition-evals.md`.

### Adaptation

- Adapted success dimensions, explicit/natural/negative trigger cases, `codex exec --json` traces, deterministic checks, structured read-only rubric review, and efficiency signals from OpenAI. The demo-app scaffold, Node runner, and exact sample prompts were not copied.
- Adapted skill-local case shape, clean baseline comparison, evidence-backed grading, and iterative review from Agent Skills. Case files live in `maintainer/evals/` rather than the public skill root.

## Review Status

- Reviewed: 2026-09-24.
- Recheck Codex CLI flags and event fields before an automated run; current
  local `codex-cli 0.149.1` exposes `--json`, `--sandbox`, and
  `--output-schema`.

## Isolation follow-up

The November 2026 pilot found unrelated user-skill reads despite a temporary
Codex home and read-only sandbox. The Codex run reference now requires a
verified filesystem and discovery boundary, a sentinel preflight, and trace
review before treating a baseline as clean. Eval case 5 is authored but has
not been run as a with-skill versus previous-version comparison. Roll back
this change by reverting the reference, case, and this note together.

## Evaluation system redesign

The evaluation skill remains the entry point. A declarative case runner now
separates shared execution from skill-specific fixtures. The runner does not
automate writing or cross-skill judgment. Its current checks cover files and
JSON values, and full trace review remains manual. The PR pilot evidence is
historical; its specialized runner and simulated PR were removed. The new runner
requires separate candidate and baseline sandboxes. New-system behavioral
comparisons must be recorded separately from the historical pilot. Roll back
by reverting the evaluation-system reference, script, tests, and skill changes.

Two synthetic fixtures (stored as `SKILL.md.fixture` to avoid marketplace
discovery) exercise the new runner with explicit skill requests and
a no-skill baseline on Codex CLI 0.169.0 (`gpt-6.1-terra`) and Claude Code
2.1.325 (`claude-sonnet-5-5`). Each candidate produced the expected output; each no-skill baseline did not.
The former Codex activation parser was unreliable, so its earlier pass is not
a validated activation result. One sample per agent and case is a smoke test,
not proof of natural routing, broad quality, or a measured improvement. The
explicit prompts name the absent skill, so the baseline is a harness check and
is not a fair estimate of the skill's benefit. Manual trace review and a fair
natural-language baseline are still needed.

### Explicit behavior coverage

`coverage_report.py` presents a maintainer-authored map of behavior IDs to runtime
files and evaluation case IDs, optionally checking case presence in a suite and
reporting recorded candidate/baseline statuses. It does not infer routing,
comparability, actual visual inspection, or quality from a path or PASS result.
Unobserved case outcomes are `NOT_RUN`. The comparison helper separately reports
invalid or unavailable candidates as inconclusive, rather than regressions.

The optional `render_review.py` renders a local Markdown index to recorded
conditions, selection, comparisons, output files, and traces. It never executes
artifacts. Inspection, visual review, and security start as unestablished and
need independent evidence. The renderer lists at most 30 files per condition.
Previous-skill comparisons require observed previous-skill selection and known,
distinct skill hashes; no-skill comparisons require evidence of skill absence.

The Python distribution also exposes the bundled utilities as `skillkit author
coverage`, `skillkit author review`, and `skillkit author compare`. A suite may
supply up to five fixture-relative image inputs to the Codex runner. Paths and
attachment submission are recorded; they do not prove visual interpretation.
Other hosts reject requested image attachments instead of dropping them.
