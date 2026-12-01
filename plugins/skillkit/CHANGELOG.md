# Changelog: skillkit

Versioned independently of the actions package. Tag prefix: `skillkit-v`.

## 0.6.26 - 2026-12-01

- Use the configured repository license for new skill scaffolds.
- Clarify the division of work between prompts and skills and show how to
  test handoffs between skills in one request.

## 0.6.25 - 2026-12-01

- Add read-only skill discovery and source comparison, with selective upstream
  adaptation for the mechanisms a user chooses.
- Add six Agent Prompt packages to the repository catalog and record the
  explicit render-and-run workflow tested in Codex and Claude Code.
- Improve skill scaffolds, authoring checks, and behavioral evaluation
  evidence, including Codex image inputs and Markdown review reports.

## 0.6.24 - 2026-11-30

- Align prompt examples with the response-preview format and support linked assets.

## 0.6.23 - 2026-11-30

- Guide authors to build and evaluate natural, task-centered prompts and concrete examples.

## 0.6.18 - 2026-11-30

- Add guidance for reusable Agent Prompts and their behavioral evaluation.

## 0.6.16 - 2026-11-29

- Bring the essential naming review decisions into the improvement entry point.

## 0.6.15 - 2026-11-29

- Make scope ambiguity and existing authorization explicit in naming reviews.

## 0.6.14 - 2026-11-29

- Refine naming decisions to use the selected catalog and distinguish evidence,
  assumptions, scope, and independent entry points.

## 0.6.13 - 2026-11-28

- Integrate natural naming, naming-family review, and capability-preserving
  consolidation into existing authoring and discovery guidance.

## 0.6.11 - 2026-11-28

- Simplify trusted evaluations with disposable local fixtures, optional baselines,
  and separate task, skill-selection, comparison, and environment evidence.
- Remove the dedicated observer and network-policy machinery. Stronger isolation
  must be established separately for untrusted or high-risk evaluations.

## 0.6.0 - 2026-11-23

- `create-skill`: the check that a skill is warranted is now step 2 of one ordered
  preflight (discover, check, contract, agreement), and it scales with the same ceremony, so a
  checkpoint reasons from the request instead of running baseline tasks. Passages that name a
  sibling skill's script say what to do without it. A new section covers retiring one skill,
  and the audit flow now asks whether each skill is warranted and checks composition.
- skillkit's own composition file now matches its instructions: `create-skill` runs its
  own lightweight cases, and `evaluate-skill` is a conditional step for isolated runs or
  an independent evaluation.
- `scripts/plugin_skills_scaffold.py contract <plugin>/<skill>` writes a `maintainer/contract.md`
  skeleton with the eight contract headings and the scenario format that
  `evaluate-skill` reads. A test keeps the skeleton parseable.
- `create-skill`: the router lists task guides first and the cross-cutting guides after,
  and its Validation rule is shorter. Rules that were restated in several guides now point at
  one place. `lightweight-evals.md` says how to turn `evals.json` into a draft suite for the
  runner.

## 0.5.0 - 2026-11-20

- `evaluate-skill` adds `scripts/render_workflow.py`, which turns a plugin's
  `maintainer/composition.json` into a Markdown page with a Mermaid diagram and a step table.
  `plugin-composition.md` describes the optional file. skillkit now ships its own, declaring the
  author-skill and adapt-source workflows across its four skills.
- `evaluate-skill` adds `scripts/composition_to_evals.py`, which drafts composition eval
  cases (end-to-end, order, handoff, missing peer, runs and skipped, retry limit) from a plugin's
  `maintainer/composition.json`. `evaluation-system.md` now says what the runner cannot grade for
  composition. skillkit ships 15 reviewed cases of its own.

## 0.4.0 - 2026-11-20

- `create-skill` adds `references/plugin-composition.md` for plugins with several skills:
  split by capability, name one owner for the whole job, hand off small results with a status,
  bound retries, and keep every skill installable alone. Routed from the plugin create and
  maintain guides. No new metadata or workflow format. A marketplace can turn on the
  `composition-checks` policy setting (`skill-quality`) to be warned about drifted copies,
  overlapping descriptions and dangling handoffs.

## 0.3.0 - 2026-11-20

- `evaluate-skill` adds `scripts/contract_to_evals.py`, which drafts eval cases from the
  acceptance scenarios in a behavior contract, and `scripts/compare_reports.py`, which flags
  regressions between two runner reports without running anything. The behavior-alignment guide
  now defines the scenario format the script reads.
- `evaluate-skill` adds `scripts/render_contract.py`, which turns a behavior contract
  into one Markdown page: purpose and scope, a Mermaid behavior map and a scenario table built
  from the acceptance scenarios, the example result, and a list of missing parts. The
  behavior-alignment guide names the headings it reads and tells the creator to show the page
  at a review gate.

## 0.2.0 - 2026-11-20

- `create-skill` checks that a skill is the right fix before creating one (baseline
  failure, correct mechanism), matches instruction strength to risk, and prunes
  instructions on evidence. New `references/justify-and-prune.md` with an ablation and
  model-upgrade re-evaluation procedure. Safety and approval rules are never removed on
  ablation alone.
- `create-skill` agrees a behavior contract with the user before creating a skill or
  changing its observable behavior. New `references/behavior-alignment.md`, routed from
  `SKILL.md` and both creation guides. Ceremony scales with risk (skip, checkpoint, review
  gate), and an unattended run never waits for an approval nobody can give. Eval cases are
  derived from the contract's scenarios.
- Skill descriptions for `create-skill`, `adapt-skill` and `review-security`
  now say when to use them, and the `pentest` and `evaluate` descriptions no longer contain a
  typo. Six over-long sentences in the `create-skill` references are split. No behavior
  change.

## 0.1.0 - 2026-11-20

- Initial public extraction of the four skills, generalised from an internal marketplace.
- `awesome-skill` renamed `create-skill`.
- `create-skill` ships `check_skill_links.py` and runs it from the scaffold's `check-skill`.
- Runner eval suites and synthetic fixtures for all four skills; `materialize_fixtures.py`.
- Added `compatibility` to every skill. Tool policy stays with the host; see the README.
- Behavioral evals are mostly unrun; one live case was run on Claude.
