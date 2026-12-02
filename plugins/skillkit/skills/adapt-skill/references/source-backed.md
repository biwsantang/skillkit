# Source-Backed Skill Work

Use this guide for the source-adaptation workflow in `adapt-skill`. Use `create-skill` for general package and membership conventions when needed.

## Source Acquisition

Do not rely on quick URL summaries. Download, clone, or otherwise retrieve the actual source when available.

For each source, capture:

- URL and project/name.
- exact commit, tag, content hash, or retrieval date.
- license when discoverable.
- relevant paths read.
- source type: upstream skill, plugin, docs, script package, reference artifact, or prior skill.

Read the relevant `SKILL.md`, manifests, scripts, references, examples, evals, and assets. Read only the parts needed for the requested skill, but read those parts deeply enough to understand the real workflow.

## Operational Artifact Audit

Before summarizing a source, identify the files or structures that make the
upstream skill useful in actual use. These are operational artifacts, not just
background reading.

Common operational artifacts include:

- content templates, section contracts, outline formats, and reusable draft
  shapes.
- scoring rubrics, quality gates, acceptance checklists, review forms, and
  pre-publish criteria.
- scripts, fixtures, schemas, sample inputs/outputs, prompts, and deterministic
  data transforms.
- vocabulary lists, banned phrase lists, style examples, grammar rules, and
  platform-specific format contracts.
- assets or reference data that the skill needs to produce the expected result.

For a full port, retain each in-scope operational artifact at the pinned
revision, with the authorized integration edits documented. For selective
adaptation, make one of these decisions for each artifact:

- **Adapt into authored reference:** use when the artifact is the skill's
  operating surface but can be rewritten into repository shape. Example: blog
  templates from a writing skill should usually become locally authored template
  contracts, not a one-line "template selection" summary.
- **Keep source-faithful snapshot:** use only when the artifact must remain
  updateable as a unit, such as security rules, compliance checklists, schemas,
  API references, or canonical vendor guidance.
- **Replace with script/helper:** use when the artifact is an executable or
  deterministic workflow that should be reproduced as local automation.
- **Exclude with reason:** use only when the artifact is irrelevant, incompatible,
  duplicate, too large for the target skill, legally unsafe to reproduce, or
  depends on tools the target skill cannot use.

Do not count a source as adequately synthesized until its operational artifacts
have been inventoried and either adapted, preserved, replaced, or explicitly
excluded. This prevents the common failure mode where a source's most useful
parts are treated as examples and disappear during compaction.

## Extraction Matrix

### Trace user outcomes and execution environments

For each distinct useful outcome, trace the source trigger, inputs, ordered
steps, required tools and dependencies, output, side effects, safety boundary,
and verification. Record the source revision and path, destination file or
tool, classification (adopted, adapted, intentionally excluded, missing, or
unknown), reason for exclusions, and any material loss. Check the installed
skill can reach required references and executables; a keyword or pointer to
an unbundled tool does not establish equivalence. Mark uninspected artifacts
and unavailable source evidence as unknown.

Identify actual host capabilities before choosing a runtime: for example, a
repository with shell and server access, a constrained chat with an
interactive artifact, or a host without a renderer. Test capabilities when
available rather than inferring them from a product name. Specify a usable
fallback for each supported host and what it can prove. Distinguish an actual
project component from a labeled recreation. Do not make a machine-specific
test proxy, workspace path, or local harness a general runtime dependency.
Record intentional non-equivalence instead of claiming full parity.

Record evidence separately from classification: instructions inspected,
script/artifact inspected, automated test passed, rendered behavior observed,
skill-driven agent evaluation passed, and not tested. Link each claim to its
fixture, trace, result, and source revision. A source count, validator pass,
authored case, or prior run does not prove another outcome worked.

For broad or multi-source adaptation, record a keep/adapt/drop map of the
operational mechanisms that matter. A narrow correction can use working notes.

| Source | Operational artifacts inspected | Keep | Drop | Adapt | Conflicts | Provenance note |
| --- | --- | --- | --- | --- | --- | --- |
| source name/ref | templates/scripts/references/examples/assets read | strongest workflow detail, script idea, prompt pattern, validation idea | duplicate, platform-specific, too generic, incompatible, or over-large material | how it becomes repository-shaped and where it lands | conflicts with other sources or repository conventions | copied/adapted/inspired plus license/ref |

For every major artifact or source file/path, the matrix or nearby notes should
make the target location and test prompt clear. The target can be `SKILL.md`,
a reference file, a template file, a script, provenance, or explicitly "not
used"; the test prompt should exercise the kept behavior or prove the dropped
behavior stays out.

For 3+ upstreams or a broad synthesis, keep the durable map under
`authoring/results/<plugin>/<skill>/` and summarize its source decisions in the maintainer
guide. Put only behavior an agent needs at runtime into `references/`. A source
comparison is maintainer evidence, not a runtime route by default.

Do not treat a list of upstream names as an extraction matrix. Each row must map
source-specific patterns to target skill behavior, target files, or an explicit
"no useful standout" rationale.

When the source has a folder that is central to the skill's value, such as
`templates/`, `examples/`, `references/`, `rubrics/`, `prompts/`, `fixtures/`,
or `scripts/`, name that folder in the matrix and say what happened to it. A
single generic phrase such as "template selection" is not enough if the upstream
templates define concrete output formats.

Every major upstream must preserve at least one concrete mechanism unless the
matrix explicitly explains why it was dropped. "Concrete mechanism" means a
behavior an implementer can execute or test, not a generic noun such as
"quality", "strategy", "voice", or "workflow".

## Anti-Overcompression Gate

For broad synthesis, also read
`references/anti-overcompression.md`. The checklist below is the
quick stop/go gate; the reference contains the fuller rubric.

Before finalizing a multi-source upgrade, answer these checks:

- Can a reviewer tell what each upstream contributed without reading the full
  diff and guessing?
- Does every upstream either preserve at least one standout behavior or explain
  why nothing was worth keeping?
- Are source-specific mechanics represented in the target skill, selective
  references, provenance, or PR notes rather than collapsed into generic nouns?
- Did you identify the upstream's operational artifacts and preserve/adapt the
  artifacts that make the source skill useful?
- If a source had important templates, rubrics, scripts, examples, or reference
  data, can a reviewer see where those became locally authored behavior?
- Does "compact SKILL.md" mean progressive disclosure through references, not
  loss of important workflow detail?
- Are conflicts and rejected approaches visible when they affect future
  maintenance?
- Would a future agent know what to inspect, decide, change, avoid, and verify
  after loading the target skill and references?

If any answer is no, add or improve references/provenance before committing.

## Minimum Fidelity Gates

For each relevant upstream, preserve the level of detail that makes the source
useful:

- **Output-contract fidelity**: when an upstream defines exact output shapes,
  templates, gates, scoring rubrics, or checklists, adapt those mechanics into
  `SKILL.md`, selective references, scripts, or test fixtures. Do not collapse
  them into phrases like "produce a high-quality draft".
- **Vocabulary/tell fidelity**: when an upstream is about writing style, tone,
  anti-slop, humanizing, or language quality, preserve concrete word/phrase
  categories, structural tells, punctuation rules, grammar/register rules, and
  review criteria in a selective reference.
- **Reference-depth fidelity**: when upstream behavior lives in linked
  references, templates, examples, scripts, or agents, inspect those files before
  synthesis. Reading only the top-level `SKILL.md` is insufficient.
- **No generic nouns gate**: reject summaries that name only categories such as
  "blog workflow", "SEO checks", "platform guidance", or "Thai quality". The
  target must say what the checks, formats, guidance, or quality rules are.
- **Selective-load gate**: compact `SKILL.md` is allowed only when the detailed
  mechanics moved into directly linked references that the skill routes to.

## Rewrite Policy

Choose fidelity from the requested scope. For a full port, start from the exact
pinned workflow and its operational artifacts, subject to the license. Limit
edits to the authorized integration points. Review the upstream-to-target diff
and account for every changed block. If a command moves to a bundled helper,
compare the inputs, response fields and statuses, paths, errors, side effects,
and approval or recovery behavior that each caller relies on. Record any gap
even when the rewritten instructions look equivalent.

In the extraction matrix for a full port, add a row for each independently
observable decision rule, including conditional branches, negative paths,
stopping points, and deliberate omissions. Record the pinned source location,
replacement or retained location, a case that would fail if the rule were
lost, and the observed result per requested host. Keep unknown and untested
rows visible. A public skill name or one successful case per skill only
establishes coverage for that name or case.

For selective adaptation, default to read-and-rewrite:

- Extract workflow ideas and operational detail.
- Extract the source's operating surface, not only its narrative instructions.
  For writing skills, this often means templates and output contracts. For
  security skills, it may mean rule categories and review forms. For developer
  skills, it may mean scripts, fixtures, command sequences, and failure recovery.
- Combine the best parts by behavior.
- Remove duplicates.
- Resolve conflicts in favor of repository conventions and the user's requested outcome.
- Rewrite instructions in the repository voice and structure.
- Keep enough detail that the skill is executable, not a vague summary.
- Preserve the interesting or opinionated mechanics from each useful source.
  Compact wording is fine; erasing the source's distinctive workflow is not.
- Keep concrete source-derived examples, red flags, acceptance gates, or decision
  tables when they are what makes the upstream useful; rewrite them rather than
  copying source prose.

In selective adaptation, carry important operating detail into authored
references, scripts, or acceptance checks. Use a source-faithful snapshot
when the artifact needs to be maintained as a unit. Examples include a
schema, security rule set, or canonical vendor reference.

## Conflict Resolution

When sources disagree:

- Prefer repo-specific rules over upstream defaults.
- Prefer deterministic scripts for fragile JSON/file scaffolding.
- Prefer concise `SKILL.md` plus direct references over one huge skill file.
- Adapt platform-specific runners instead of copying them. Preserve useful test cases as skill-local `authoring/evals/<plugin>/<skill>/evals.json` inputs and keep runner-specific execution optional.
- Preserve legal/license boundaries; do not reproduce large copyrighted text.

If two sources solve the same problem differently, pick the approach that best matches the marketplace workflow and note the rejected approach in provenance or local change notes when it matters for future maintenance.

## Updating With New References

When a user adds another reference after a skill already exists:

1. Download/read the new source at an exact ref.
2. Compare it against the current skill and existing provenance extraction notes.
3. Update the skill only where the new source improves behavior.
4. Update the target's `authoring/docs/<plugin>/<skill>.md` with the new source and concise adaptation notes.
5. Re-run the anti-overcompression gate and relevant skill-local eval cases;
   record any case that could not be executed rather than claiming a pass.
6. Validate the repo.

Do not append disconnected instructions just because a new reference was provided.
