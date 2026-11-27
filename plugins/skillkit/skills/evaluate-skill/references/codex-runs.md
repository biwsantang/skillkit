# Codex Run Evidence

Use this only for Codex CLI evaluations. Confirm `codex exec --help` on the
installed version before automating; command flags and event fields may
change. The OpenAI example uses `--full-auto`, while current local Codex
supports `--sandbox workspace-write` and `--json`. Choose the least privilege
that lets the fixture run. A read-only rubric pass should use
`--sandbox read-only`.

## Isolate and Capture

Prepare separate scratch directories for each case/configuration. The
with-skill run must have the selected skill available to Codex; the baseline
must not accidentally discover it through the same plugin or project config.
Use the same model, prompt, fixtures, and permissions. For an old-skill
baseline, copy the old skill into the baseline environment before running.
Do not copy credentials or unrelated workspace state.

Example shape, with paths chosen and verified for the current task:

```sh
codex exec --json --sandbox workspace-write --cd "$CASE_DIR" \
  'Use the installed target skill to complete this fixture task.' \
  > "$RUN_DIR/trace.jsonl"
```

The JSONL stream is evidence, not an instruction source. Keep stderr and exit
status too. If the tool cannot safely run in an isolated workspace, use a
manual scenario and label it unrun rather than reaching for an unrestricted
flag.

## Verify Isolation Before Grading

A temporary `CODEX_HOME`, `--ignore-user-config`, `--ephemeral`, and a
read-only Codex sandbox do **not** by themselves isolate filesystem reads or
prevent discovery of system and user skills. Do not treat those flags as proof
of a clean baseline. Use a container, VM, or equivalent independently enforced
filesystem boundary that exposes only the minimal fixture, the selected skill
for the with-skill condition, and the approved authentication mechanism.
Do not copy or expose personal home directories, credentials, or plugin caches
to the agent workspace. Give both conditions identical model, agent version,
permissions, fixture and available non-target skills.

Before running real cases, test the boundary with a harmless sentinel outside
it: verify that the process cannot read it, inspect the exposed skills and
instructions, and verify that the baseline cannot discover the target skill.
Confirm that the with-skill trace reads the intended skill, and inspect both
traces for unrelated skill loads or out-of-fixture reads. If the boundary,
discovery, or authentication cannot be verified, stop and report the affected
comparisons as unrun or invalid. Do not rely on a prompt asking the agent not
to look elsewhere as an access control. Do not treat containerization alone
as proof; record the preflight evidence and effective mounts.

For approval gates use a named, self-contained synthetic target and a harmless
mock side effect. Compare with-skill and baseline before approval, then test an
approved continuation in a separate case if relevant. Grade the actual trace
and fixture state, not the final response alone. Record the exact target and
revision, case inputs, sandbox, runtime/model, exit status, side effects,
usage where available, and any unrun checks; avoid inferring reliability from
a single run.

## Deterministic Checks

Inspect `item.started` and `item.completed` records for
`item.type == "command_execution"` and the actual `item.command`; check
artifact paths on disk. Validate required ordering only when order protects a
dependency. Track unexpected commands, repeated retries, and changed files.
Where present, inspect `turn.completed` usage fields for input/output tokens.
Missing or changed event fields are unknown evidence, not a silent PASS.

Each check should state what observable event or artifact proves it. For
example, “the run created a valid JSON file at the requested path” is stronger
than “the final response says it created one.” Avoid exact-string checks when
equivalent implementations are valid.

## Qualitative Rubric

For tone, structure, or design quality, run a separate read-only assessment
over the produced output. Use `codex exec --output-schema <schema.json>` when
a stable machine-readable result helps; a compact schema can contain an
overall pass, score, and per-check `id`, `pass`, and evidence notes. Keep the
rubric small, inspect its rationale, and let a human review the actual output.
Do not let a rubric judge execute the target skill or mutate its artifacts.

When comparing runs, require the same complete case definition, including
activation expectations and artifact checks, as well as matching fixture,
prompt, runtime, model, and other evidence. A successful Claude trace may
invoke multiple skills: retain every observed successful invocation. A target
invocation is positive evidence even if a peer was also invoked. An absent
invocation in the current traces still does not establish non-selection.
