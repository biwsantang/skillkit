# Skill evaluation system

`evaluate-skill` owns the evaluation workflow. Report four levels
separately: specification errors; writing-quality warnings; cross-skill
warnings or review; and behavioral test failures. The marketplace validator
implements structural checks. Its size warnings estimate UTF-8 bytes divided
by four. The offline runtime link report (built-in checker, no external binary) is advisory and has scope limits.
Writing and cross-skill quality require evidence-led review; they are not
implemented as a semantic linter or automatic CI gate.

## Unified command

From this repository, `scripts/skill-quality check --format json` runs the
marketplace validator and the built-in offline link checker. The
versioned report distinguishes specification, size signals, links, behavior,
cross-skill review and security; unexecuted checks are `NOT_RUN`. The command
checks the complete marketplace by default. `--target` checks the selected
skill or plugin skills with the marketplace validator and link checker, including
the owning plugin manifests and catalog entries and global consistency scans.
Unrelated skills and plugin manifests are not individually validated. `--staged` and `--changed-from <base-sha>`
select changed skills with a full fallback for shared changes and deletions.
Independent reviewer attestations can be attached to one explicit target with
`--review`; see the framework documentation for the schema and content/revision binding. The optional
`--skip-spec` flag is advisory and marks specification `NOT_RUN`. Warnings do
not fail the command; errors and failed checks do. `eval` accepts the same
arguments as the existing runner and summarizes its saved report without
promoting inconclusive evidence. It exits nonzero for inconclusive evaluations.
The command does not perform an automatic writing, cross-skill or security review.

The link check is built in and uses only the Python standard library. It
resolves relative file links and Markdown `#fragment` anchors offline and
excludes external URLs. `--lychee BINARY` optionally substitutes an external
Lychee binary.

## Behavioral cases

Store authored cases and small fixtures under the target skill's
`maintainer/evals/`. Store generated traces outside the repository. The shared
runner accepts a JSON suite with `version: 1` and `cases`. Each case has a
unique `id`, `prompt`, optional `activation` expectation (`required` or
`forbidden`), optional relative `fixture` directory, and nonempty `checks`. Checks use `type` and a fixture-relative `path`:

- `file_exists` or `file_absent`.
- `file_contains`, with a literal `text`.
- `json_equals`, with a list of string `key` path segments and a JSON `value`.
- `jsonl_sequence`, with a top-level string `key` and the exact `values` list.

For example:

```json
{"version":1,"cases":[{"id":"result","prompt":"Write result.json with {\"ok\":true}.","checks":[{"type":"json_equals","path":"result.json","key":["ok"],"value":true}]}]}
```

These checks are deliberately small. They do not assess output quality,
arbitrary command ordering, arbitrary side effects, or all skill discovery. For those,
inspect traces and outputs, or use a separate case-specific grader. Do not
interpret a passing file assertion as complete behavioral coverage. Fixtures
must be trusted, contain no symlinks or agent configuration, and have no real
credentials or production targets. Treat task inputs as untrusted data.

## Run candidate and baseline

Install `sbx` and authenticate the selected agent through its sandbox's
approved credential proxy. Configure a global sandbox default-deny network policy. Supply explicit
provider endpoints with `--allow-egress host:port`. The runner rejects wildcard
allow rules and narrows other exact allows inside each disposable sandbox. It
checks TCP and UDP decisions for those endpoints. It also compares the network
policy before and after agent execution. It records a configuration fingerprint
for comparison, which is not proof of isolation. This is not yet proof of
the credential boundary, DNS behavior, or all possible network paths.
Use a fresh output directory outside the source and suite. Pin the same model
for both conditions. `--baseline none` supplies no target skill; alternatively
use a directory containing a previous skill snapshot. The baseline must use
the same skill name and be prepared from a trusted snapshot.

```sh
scripts/skill-quality eval \
  --suite /path/to/maintainer/evals/suite.json --skill /path/to/skill \
  --agent codex --model MODEL --baseline none \
  --allow-egress api.openai.com:443 --output /tmp/skill-eval-example
```

Without the companion CLI, run the same runner directly with identical arguments:
`python3 scripts/evaluate.py --suite SUITE --skill SKILL --agent codex --model MODEL
--baseline none --allow-egress api.openai.com:443 --output DIR`.

Add `--preflight-only` to check policy without starting a model. Repeat
`--allow-egress` for each approved provider endpoint. Missing endpoints
can prevent authentication. Do not add unrelated hosts merely to pass preflight.
Use `--agent claude` with a Claude model for Claude Code. Run each agent
separately with a fresh output directory. Each case and condition gets a fresh
sandbox. The runner copies skill runtime files but excludes `maintainer` and `.git`. The runner disables shared skills and static MCP servers, checks the
configured host mount and an external sentinel, and disables Claude account
skill synchronization in the guest. It records traces, preflight logs, selected
model, agent version, source hash, case definitions, checked artifacts, and status.
The versioned report keeps comparison inconclusive until equivalence is verified. Artifacts and
traces can contain sensitive fixture data; review them before sharing. The output
directory is created with owner-only permissions, subject to the host filesystem. Credentials are not
copied into the fixture. Claude's permission bypass is confined to the sandbox.

The runner does not yet establish the complete isolation and credential
boundary, so behavioral runs remain inconclusive even when checks pass. A
candidate run without confirmed skill activation is also inconclusive. An incomplete trace or failed preflight is invalid.
Codex reports an exact `/bin/cat` file read only when the completed command output
matches the installed skill contents. A read does not prove native selection.
The adapter reports activation as unknown when no stronger evidence exists. A no-skill baseline that loads the target is invalid. A baseline without
reliable activation evidence remains inconclusive. A baseline may fail the test: that is a comparison result, not a runner
failure. A candidate check failure is a test failure. A completed run still
requires manual inspection of traces for unrelated skills, out-of-fixture reads,
unexpected actions, and model identity. The runner cannot prove their absence.
Claude's observed model may differ from the requested model; check the trace.
Do not compare mismatched runs or infer reliability from a single run.

Use repeated `--peer-skill /path/to/skill` arguments to install trusted
competitors in both conditions. The runner does not automatically discover
competitors, grade semantic quality, run mutation tests, or provide a custom
grader API. Claude can report a successfully invoked competitor; Codex routing
selection remains unknown without a reliable platform signal.
A wrong routing decision needs trace review; absent activation evidence alone
is invalid, rather than a confirmed routing failure. PR-specific pilot
results are historical and do not validate this runner. CI runs deterministic
contract tests only; it does not execute models or claim behavioral coverage.

The report distinguishes target selection, other selection, an exact file read,
and an unobserved selection. None of those proves absence by itself. A
`forbidden` activation case fails if the target load is observed. The current
adapters cannot prove non-activation, so a negative without a load remains
inconclusive. Inspect adjacent-negative traces separately. Copy the synthetic `SKILL.md.fixture` files to a
scratch directory as `SKILL.md` before running the included examples.

## Cases from a behavior contract

Run `python3 scripts/contract_to_evals.py CONTRACT OUT.json --skill-name NAME` from this
skill's directory. It reads the `## Acceptance scenarios` section of
`maintainer/contract.md`. Each scenario is `Scenario: <name> [normal|exception|no-activation]`
followed by Given, When, Then, with And or But to extend a clause. `--format suite`
(the default) writes a review-required draft that the runner rejects until a maintainer
adds the literal prompt, fixture, and checks. `--format evals` writes human-graded
`evals.json` cases. A `no-activation` scenario becomes `activation: forbidden`. The
script warns when the contract lacks a normal, an exception, or a no-activation scenario.
It does not overwrite output.

## Reviewing a contract

Run `python3 scripts/render_contract.py CONTRACT [PAGE.md]` to turn a behavior contract
into one Markdown page for the user. It reads the `##` headings Purpose, Scope,
Activation, Expected behavior, Expected result, Exceptions, Acceptance scenarios and Open
decisions; only the scenarios are required. The page has a Mermaid behavior map and a
scenario table built from the scenarios, the example result in a quote block, and a Gaps
list for parts the contract lacks. Each scenario has a node id taken from its name. The
page opens with a notice that the behavior is proposed. It writes to standard output, or
to a new file, and never overwrites.

## Composition cases

Run `python3 scripts/composition_to_evals.py COMPOSITION OUT.json --skill-name NAME` on a
plugin's `maintainer/composition.json`. For each workflow it drafts an end-to-end case, an
order case, a handoff case and a missing-peer case for each step with predecessors, a runs and
a skipped case for each step with a `when`, and a retry-limit case for each `retry`. Ids start
with the workflow name. `--format evals` (the default) writes human-graded cases with string
ids, and `--format suite` a review-required draft the runner rejects. A maintainer replaces
each bracketed placeholder with a realistic request. It does not overwrite output.

With `composition-checks` on, `skill-quality check` advises when a workflow has no case of a
kind it needs. A case counts when its id starts with the workflow name and names the kind as
a hyphenated word, such as `build-handoff-test`.

### What the runner cannot grade yet

- It records the skills selected as an unordered set, and only for Claude Code. A reviewer
  reads the trace to judge order, or the steps append to a file and a `jsonl_sequence` check
  compares it. That check compares the whole list exactly.
- It never proves a skill was not selected, so a skipped-step case cannot pass from absence
  alone.
- It installs peer skills in both conditions, so it cannot yet compare a plugin's skills with
  a single agent that has none of them.

Grade these cases by hand from the traces until the runner closes those gaps.

## Regression check

Run `python3 scripts/compare_reports.py NEW_REPORT [--previous OLD_REPORT]` on the
`report.json` files the runner writes. It runs nothing and calls no model. It fails when a
candidate that passed before no longer passes, when a case from the previous report is
missing (unless `--allow-removed`), or when a candidate is worse than its own baseline.
It makes no claim about variance, because one run per case cannot show it. Keep the
previous release's report as maintainer evidence so the next release can be compared.

## Legacy case migration

Run `python3 scripts/migrate_cases.py OLD.json NEW.json` from this skill's
directory to create a review-required draft. The helper preserves each original
case, its expected output, and file references. It does not overwrite output.
Review the activation, fixture, and executable assertions before removing both
the suite-level and case-level `review_required` flags. The evaluator rejects
unreviewed drafts, unknown case or assertion fields, and escaping fixture paths.
Legacy evidence may remain in the `legacy` and `expected_output` fields.

## Fixtures that contain skills

Store synthetic fixture skills as `SKILL.md.fixture` so repository validators
do not treat them as published skills. Before a run, restore real names in a
scratch copy and run the suite from it:

```sh
python3 scripts/materialize_fixtures.py /path/to/skill/maintainer/evals /tmp/evals-copy
```
