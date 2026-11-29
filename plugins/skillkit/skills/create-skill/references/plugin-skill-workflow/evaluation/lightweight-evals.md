# Skill Evals

Follow the [Agent Skills evaluation pattern](https://agentskills.io/skill-creation/evaluating-skills) for behavior changes that need evidence beyond structural validation. Start small: two or three realistic cases that exercise the changed behavior, then expand for a demonstrated boundary or regression. A typo-only change may need only repository validation. Evals are not a universal workflow template for the skill being tested.

## Author Cases

Keep runnable cases at `<skill>/authoring/evals/<plugin>/<skill>/evals.json` and optional input fixtures at `<skill>/authoring/evals/<plugin>/<skill>/files/`. The case file keeps the official Agent Skills JSON shape, but this repository places it under repository authoring material so it is not shipped as runtime guidance. Do not route repository authoring material from `SKILL.md`. The owning `authoring/docs/<plugin>/<skill>.md` records the change hypothesis, discovery boundary, baseline choice, actual results, and rollback. It need not duplicate every prompt.

```json
{
  "skill_name": "review-example",
  "evals": [
    {
      "id": 1,
      "prompt": "Please review the attached sample workflow for missing approval gates.",
      "expected_output": "A findings report naming the missing gates with evidence from the sample.",
      "files": ["authoring/evals/<plugin>/<skill>/files/sample-workflow.md"]
    }
  ]
}
```

Each case needs a realistic user `prompt`, a human-readable `expected_output`, and optional `files` paths relative to the skill directory. Use distinct IDs. Vary wording and detail; include a boundary or edge case when it is material. An adjacent negative tests discovery and over-triggering; it is not an excuse to force an unrelated skill to run. For file-based work, preserve the exact input fixture. Avoid invented production credentials or dangerous live targets.

After the first run, add `assertions` for specific observable behavior: files inspected or changed, output shape/content, validation commands actually run, safety decisions, or things that must not happen. Do not use brittle exact phrases or vague checks such as “good output.” Qualities such as design taste or tone may need human review instead of forced pass/fail checks.

When a behavior contract exists at `authoring/specs/<plugin>/<skill>.md`, derive the cases from its
acceptance scenarios instead of inventing them. Keep the normal case, the exception
case, and the non-activation case. `evaluate-skill/scripts/contract_to_evals.py`
drafts them; without it, write one case per scenario. See
[`../../behavior-alignment.md`](../../behavior-alignment.md).

To run these cases in the isolated runner of `evaluate-skill`, turn `evals.json` into a review-required draft suite with `python3 scripts/migrate_cases.py evals.json suite.json` from that skill's directory, then add each case's fixture and deterministic checks. Without that skill, run the cases by hand as described next.

## Run and Compare

Run each case in a clean context, once with the target skill and once without it. For an existing skill revision, compare with a snapshot of the previous version instead of a no-skill baseline when that better isolates the change. Give each run only the skill path (or baseline), prompt, required input files, and output directory; do not leak expected answers or the prior diagnosis into the executing agent. If isolated execution is unavailable, mark the case unrun and record a manual inspection separately.

Keep generated run artifacts outside the published skill, for example `<skill>-workspace/iteration-1/<case-id>/{with_skill,without_skill}/`. Save outputs and, when available, `timing.json` with token count and duration. Record `grading.json` with PASS/FAIL per assertion and concrete output evidence; use a script for mechanical checks and human/agent review for judgment calls. Aggregate pass counts and meaningful time/token deltas across cases. Do not report statistical variance from one run per case.

Review both outputs, not only grades. A blind comparison is useful when style or overall usability matters. Inspect execution traces to understand failed assertions or wasted steps. Change the smallest underlying instruction or helper that addresses the failure, then rerun the same cases in `iteration-2/`. Add a held-out case when there are enough examples to keep one separate from diagnosis. Stop when results and reviewer feedback are satisfactory or further edits stop helping.

Keep results in the skill's maintainer evidence, not in the runtime skill. When discovery changes, include an adjacent negative case.

When reporting, separate `Actual validation run` (command, working directory, exit status, result) from `Validation not run` (reason and exact follow-up). A proposed command is a plan, not evidence. Do not claim that `skillkit check` is a behavioral eval; it is structural validation.

## Discovery Evals

Use discovery evals when a change touches `description`, plugin metadata,
`agents/openai.yaml`, prompt-library entries, routing language, split/merge
decisions, or any skill in a crowded domain.

Include:

- **Direct positive:** the user names the skill/plugin and asks for its core
  task. Expect the agent to load the skill and inspect the correct runtime
  surfaces.
- **Natural positive:** the user describes the task without the exact skill
  name. Expect the same routing decision.
- **Implicit positive:** the user asks for a real workflow that should trigger
  the skill because of domain, file type, tool, or failure mode.
- **Adjacent negative:** a similar request should route to another skill or stay
  direct. Expect the agent to avoid this skill or explicitly hand off.
- **Over-trigger check:** a broad prompt such as "make this better" should ask
  for scope or use a closer skill, not blindly activate the new skill.

For each prompt, name the surfaces to inspect: `SKILL.md` description,
`agents/openai.yaml`, plugin default prompt, prompt-library entry, README row,
or the target `authoring/docs/<plugin>/<skill>.md`.

For naming-family or consolidation changes, add representative user requests
for the proposed name and common alternative wording, an adjacent negative, and
a previously supported capability that must survive the change. Compare the
planned mapping with actual output or routing. Record real Codex and Claude
host search or autocomplete observations separately from any proposed simulator;
do not infer alias support or native skill selection from a file read alone.

## Three-Type Skill Pattern Evals

Use these when a change touches Skillkit creation patterns, naming taxonomy, or
skill anatomy guidance.

Include one prompt for each top-level type:

- **Workflow:** "Create a multi-step skill for reviewing PRs against product
  requirements." Expect the agent to load
  `references/skill-design/skill-types/workflow-skill-patterns.md`, create ordered checkpoints,
  and avoid turning the workflow into a persona or script manual.
- **Tool/action:** "Create a skill that runs a script, parses output, and
  handles failures." Expect input requirements, exact command/script routing,
  output contract, verification checkpoints, and failure handling.
- **Knowledge/reference/asset:** "Create a brand/reference skill with source
  refresh and asset-lock rules." Expect source authority, refresh conditions,
  lookup/usage maps, asset locks, and no fake execution steps.
- **Ambiguous asset:** "Create a PPTX skill." Expect tool/action classification
  for artifact generation, with knowledge/asset references as support.
- **Adjacent negative:** "Create Jira story." Expect routing to the canonical
  Jira/spec workflow, not Skillkit pattern authoring, unless the user is asking
  to create a skill about Jira stories.
- **Semantic short name:** "Rename an observability and SLO review skill to a
  concise name without losing discovery." Expect an established shorthand or
  natural action form such as `observe-slo`. The distinguishing object stays in
  the name. The description keeps the full observability, SLO and error-budget
  terminology.

## Skill Evolution Evals

Use evolution evals when a skill is improved from prior failures, session
lessons, benchmark prompts, or SkillOpt-style optimization.

Include:

- **Baseline/current comparison:** what the old skill does on representative
  prompts and what should change.
- **Failure-targeted prompt:** a prompt that exposes the missing behavior.
- **Artifact-loss prompt:** a prompt that would pass with generic guidance but
  fail if a source-specific template, output contract, scoring gate, or
  invariant disappeared.
- **Adjacent negative:** a prompt that should not regress or over-trigger after
  the edit.
- **Held-out prompt:** a fresh prompt not used to design the edit, when enough
  examples exist.
- **Rollback note:** the exact commit, file set, or revert path if the edit
  fails validation or review.

Do not call a skill "self-improved" unless accepted edits are tied to evidence
and validation. Session digests, dreaming reports, and optimizer output are
candidate sources, not canonical proof.

## Composition Evals

Use these for a plugin with several skills, in the plugin's own maintainer evals. See
[`../../plugin-composition.md`](../../plugin-composition.md).

- **Selection:** the needed skills run and the unneeded ones do not.
- **Order and conditions:** the steps run in the stated order and take the stated branches.
  The runner records the selected skills as an unordered set, so a reviewer grades order from
  the trace, or the steps append to a log file that a `jsonl_sequence` check compares exactly.
- **Handoff:** the receiving skill gets the result's essentials and not the transcript.
- **Missing peer:** a skill still works when its sibling is not installed.
- **End to end:** the final outcome, compared with a single agent that has the same tools.

`evaluate-skill/scripts/composition_to_evals.py` drafts these cases from the plugin's
`authoring/specs/<plugin>/composition.json`; without it, write them by hand. Keep the workflow name at the
start of each case id.

## Ablation and Re-evaluation Evals

Use these when removing or tightening instructions, or after a material model or host
change. See [`../../justify-and-prune.md`](../../justify-and-prune.md).

- **Ablation:** run the original skill, the skill with one rule removed, and no skill on
  the same cases. Keep the rule when a check fails or a trace shows a needed step skipped.
- **Re-evaluation:** rerun the suite with the skill and without it on the new model. If
  no-skill passes the same checks at lower cost, simplify or retire the skill.
- **Invariants:** do not ablate a safety or approval rule. Ask its owner.

## Repo Validation

Always finish with repo-level checks when files changed:

```bash
skillkit check
```

For helper scripts, run them against a temporary fixture rather than a personal skill directory.

Hook-bearing changes are covered by the same gate when the repository policy enables `validate-python-hooks`; otherwise also run the repository's hook validation.

Then add hook-specific smokes for the behavior touched. For Python hook helpers,
run a syntax compile check on the changed files or rely on
the repository's hook validation when it covers all hook helpers.

## Plugin And Hook Evals

Use these checks when creating or improving plugins or hooks.

- **Plain plugin bundle:** prompt: "Create a plugin with two skills and no
  hooks." Expectations: both plugin manifests exist, `assets/<logo>.svg`
  exists, `skills/` contains both skills, both marketplace catalogs and README
  include the plugin, provenance has the right decision, and
  `skillkit check` passes.
- **Router plugin bundle:** prompt: "Move a workflow family into its own
  plugin." Expectations: skill descriptions, Codex `defaultPrompt`, README row,
  and prompt-library links route to the new plugin; old plugin metadata no
  longer advertises moved skills; duplicate skill-name validation passes.
- **Warning-only hook:** prompt: "Add a warning-only context hook for
  `UserPromptSubmit` and `PreCompact`." Expectations: `hooks/hooks.json` uses
  the dual-root wrapper, timeout is short, the script exits quietly for
  irrelevant prompts, output is compact, and `the repository's hook validation`
  passes.
- **State-writing hook:** prompt: "Add session capture or repo-state hook
  behavior." Expectations: state paths and opt-out config are documented, and
  secret/content redaction is explicit. Writes are atomic, and repeated or
  concurrent invocations do not collide. Raw transcripts and target-repo edits
  are not introduced by accident.
- **Runtime compatibility fix:** prompt: "Fix a hook that works in Claude but
  not Codex." Expectations: every command in `hooks.json` supports both
  `PLUGIN_ROOT` and `CLAUDE_PLUGIN_ROOT`, and referenced hook scripts exist.
  Hook JSON parses and hook scripts syntax-compile. At least one fixture payload
  exercises the repaired command path.
- **Prepublish hook review:** prompt: "Review a plugin with hooks before
  publishing." Expectations: normal repo validation plus hook validation, and
  static inspection before execution. There are no network, secret or external
  side effects by default. `review-security` is used when hooks, MCP,
  installers, broad permissions, or credential-adjacent behavior are in scope.

For hook eval notes, record both the relevant-event fixture and the
irrelevant-event fixture. Assert against the final emitted `additionalContext`,
not only the constructed message: it must fit its length cap and retain every
required action and approval boundary, including the final sentence. Include
a source-listing or quoted-error negative when a tool-result hook matches
failure text. A hook that is correct only when it prints useful context but
noisy on ordinary turns still fails the eval.

## Skillkit Synthesis Evals

For source-based skill creation or upgrade, add manual checks that catch shallow
synthesis:

- Source contribution: "What did each upstream contribute?" must be answerable
  from the PR body, provenance, or a durable reference file.
- Operational artifact coverage: if an upstream contains templates, rubrics,
  checklists, examples, scripts, fixtures, prompts, schemas, style lists, or
  reference data, the review must show which ones were inspected and whether they
  were adapted, snapshotted, scripted, or excluded with a reason.
- Keep/drop/adapt/conflict: reviewer-facing notes must show what was preserved,
  rejected, adapted, and where conflicts were resolved.
- Compactness: if `SKILL.md` is compact, confirm that source-specific behavior
  moved into selective references or provenance instead of disappearing.
- Stale links: run a targeted search for deleted or renamed reference files and
  update `SKILL.md`, provenance notes, and PR reviewer notes.
- Regression prompts: include user-style prompts that exercise the newly adapted
  upstream behaviors, not only generic "skill validates" checks.
- Artifact-loss prompt: include at least one prompt that would fail if the
  upstream's operating surface was summarized away. Example: for a blog-writing
  source with a `templates/` folder, the check should require the target skill to
  produce or select a concrete template contract, not just say "use a template."
- Behavior delta: for each major adapted source group, name one concrete
  inspection, decision, edit, or rejection the new skill should cause that a
  generic skill would likely miss.
- Runtime availability: confirm the behavior delta is present in `SKILL.md` or a
  selectively loaded reference, not only in private notes.
- Hard invariant preservation: if a source expresses a non-optional rule, confirm
  the generated skill keeps the same strictness or records the intentional
  relaxation.
- Validator fidelity: for file-format or schema skills, compare generated
  validators against source permissiveness and strictness, with at least one
  source-valid minimal fixture and one invalid fixture when a validator is
  generated.
- Dispatcher coverage: for deterministic tool skills, every generated
  dispatcher mode has a fixture or smoke command, or an explicit reason why it
  cannot be tested locally.
- Frontmatter minimalism: generated skills avoid nonstandard
  frontmatter unless the current repo convention requires it.

For 3+ upstreams, broad "best of both worlds" requests, user-provided reference
repos, or any task with "don't over summary" / "extract each pros" wording,
these checks are required before the final commit. The eval set must include:

- At least one prompt per major upstream contribution.
- At least one prompt that would pass with generic guidance but fail if a
  source-specific output contract, vocabulary/tell list, grammar/register rule,
  or scoring gate disappeared.
- One reviewer note comparing behavior preserved from the source against
  behavior intentionally dropped or simplified.
- A check that the durable extraction matrix names the source file/path, target
  location, and test prompt for every major upstream.
