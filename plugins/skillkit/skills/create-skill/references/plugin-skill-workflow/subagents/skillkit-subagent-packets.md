# Skillkit Subagent Packets

Use this reference when `create-skill` work is too large for a single linear
pass. This is Skillkit's domain-specific packet file. Read the general target
skill design guidance in
`references/skill-design/subagents/subagent-patterns.md` first when deciding
whether subagents are useful.

Do not copy this file into generated skills. If a Blender skill, QA skill, or
research skill needs subagents, create a domain-shaped packet file for that
skill instead.

## When To Use

Use Skillkit packets when one or more are true:

- The user explicitly asks for subagents, multi-agent work, orchestration, or a
  large workflow skill.
- The skill spans multiple plugins, source repositories, upstream skills,
  hooks, scripts, templates, manifests, or eval surfaces.
- The request needs independent source discovery, overlap checks, synthesis
  critique, security review, or isolated forward testing.
- The user asks for "best of both worlds", "extract each pros", "don't over
  summary", a broad upgrade, or a workflow that would otherwise create a huge
  `SKILL.md`.

Stay direct when the task is a narrow wording fix, a single-file reference
update, a known plugin registration change, or a validator-only repair.

## Lead Contract

The lead must:

1. Classify the task, target skill type, repo boundary, sources, and validation
   gates before spawning workers.
2. Define packets with clear input paths, output contracts, exclusions, and stop
   conditions.
3. Keep final write authority. Worker outputs are evidence, extraction,
   critique, or eval notes, not automatic patches.
4. Reconcile overlaps and contradictions before editing.
5. Keep `SKILL.md` compact by routing durable detail into selective references,
   scripts, templates, or provenance notes.
6. Run final repo validation and report actual results.

## Packet Types

Choose only packets that materially help the request.

| Packet | Use when | Output contract |
| --- | --- | --- |
| Source scout | Upstream or local sources are unclear, numerous, or likely to drift. | Exact URLs/paths, refs or retrieval dates, licenses, relevant files read, and gaps. |
| Overlap auditor | A new skill/plugin might duplicate an existing skill. | Closest existing skills/plugins, trigger conflicts, improve-vs-create recommendation. |
| Extraction mapper | Several sources contain templates, scripts, prompts, rubrics, or examples. | Source-to-target matrix rows: keep, adapt, drop, conflicts, target file, and test prompt. |
| Synthesis critic | The draft may over-compress, mix anatomies, or lose source behavior. | Blocking issues, missing operational artifacts, compactness risks, and suggested target locations. |
| Isolated evaluator | The skill behavior needs a forward test or artifact-loss check. | User-style prompt, context provided, observed behavior, pass/fail, and leaks avoided. |
| Security reviewer | The change touches hooks, MCP, installers, scripts, permissions, credentials, or external execution. | Findings or clear no-finding result, with exact files and required follow-up. |

Workers should not receive expected answers, private extraction conclusions, or
the intended fix when the goal is isolated validation. For critique packets, it
is fine to provide the draft and ask the worker to attack the result.

## Packet Templates

### Source Scout

```text
Inspect these candidate sources for a Skillkit change:
<paths or URLs>

Return:
- source name, URL/path, exact ref or retrieval date, license when discoverable.
- relevant files read.
- operational artifacts found: templates, scripts, prompts, rubrics, examples,
  fixtures, schemas, manifests, hooks, or assets.
- gaps or sources that should not be used.

Do not draft the final skill. Do not edit files.
```

### Overlap Auditor

```text
Search the skill marketplace for overlap with this requested skill:
<requested trigger/domain>

Return:
- closest existing plugins/skills and exact paths.
- trigger or behavior conflicts.
- improve-existing versus create-new recommendation.
- files that the lead should inspect next.

Do not edit files.
```

### Extraction Mapper

```text
Create extraction rows for these sources:
<source paths/refs>

For each source, map operational artifacts to:
- keep, adapt, drop, conflicts.
- target location in the skill/plugin.
- one user-style test prompt that would exercise the kept behavior.

Do not write final prose. Do not omit source-specific mechanics.
```

### Isolated Evaluator

```text
Forward-test this skill behavior with only the context below:
<target skill path>
<user-style prompt>
<minimum raw artifacts>

Return:
- files inspected.
- actions the skill would take.
- missing validation or unsafe assumptions.
- pass/fail against the prompt, without assuming the expected answer.

Do not edit files unless explicitly asked.
```

## Integration Rules

- Resolve duplicate worker findings before editing.
- Preserve contradictions that affect future maintenance; record them in
  provenance notes, extraction references, or PR notes.
- If workers disagree, prefer exact repo evidence, current source refs, and
  repository conventions over generic advice.
- Do not merge worker artifacts into runtime files unless they are compact,
  durable, and selectively loaded.
- If a worker discovers an existing skill should be improved instead of
  creating a new one, stop the create path and update the closest existing
  skill.

## Validation Barrier

Skillkit packet use is incomplete until the lead records:

- which packets were used, or why the task stayed direct.
- source refs/retrieval dates and operational artifacts inspected.
- what changed in `SKILL.md`, references, scripts, manifests, marketplace
  files, README, and the owning `authoring/docs/<plugin>/<skill>.md`.
- actual validation commands, working directory, exit status, and result.

At minimum for Skillkit changes:

```bash
skillkit check
```

Hook-bearing changes are covered by the same gate when the repository policy enables `validate-python-hooks`; otherwise also run the repository's hook validation.

For broad source synthesis, also apply anti-overcompression and lightweight eval
checks. Subagents should make those checks harder to skip, not replace them.
