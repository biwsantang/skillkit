# Knowledge, Reference, And Asset Skill Patterns

Use this reference when a skill's main value is durable context: schemas, source maps, lookup tables, brand or employee references, mascot identity, policy packs, or reusable assets.

## Core Shape

Knowledge/reference/asset skills should make trusted context easy to load
without pretending to execute a workflow. Select only the useful elements
below; a small stable reference may need no refresh procedure or separate
quality-check section:

1. `Purpose`: the context or identity this skill anchors.
2. `Source Boundary`: authoritative sources, refresh rules, and what is explicitly out of scope.
3. `Lookup Or Usage Map`: tables, schemas, source maps, asset paths, examples, or decision rules.
4. `When To Refresh`: conditions that require re-reading Confluence, SharePoint, repos, public web, upstream docs, or local assets.
5. `Output Guidance`: how the agent should cite, summarize, apply, or hand off the reference.
6. `Quality Checks`: stale-source checks, asset-lock checks, source-map completeness, or anti-hallucination rules.

## Detailed Anatomies Under This Type

| Detailed anatomy | Use inside knowledge/reference/asset type when |
| --- | --- |
| Concept/vocabulary skill | Shared terms, rejected framings, principles, or review vocabulary drive quality. |
| Passive reference | The skill stores syntax, facts, policy, thresholds, schemas, or examples. |
| Fillable working template | The reference is an operating artifact for capture, synthesis, decisions, or outputs. |
| Deepening reference | Advanced context loads only for a specific branch. |
| Dispatch/variant reference | Language, framework, provider, domain, or tool variants need selection. |
| Brand/reference asset skill | The skill anchors a visual, voice, mascot, employee, or brand identity. |

## SOTA Pattern Rules

- Keep knowledge skills sharp: tables, examples, source maps, and concrete rules beat broad essays.
- Put source freshness and authority rules near the top when context can drift.
- Prefer flat references directly linked from `SKILL.md`; avoid deep chains that hide the real knowledge.
- Use examples for schemas, syntax, and brand usage; one valid example is usually stronger than a long explanation.
- For stable organization identity, a few representative examples are not enough:
  preserve the complete known canonical catalogue, aliases, source boundary,
  refresh rule, and the distinction between that durable context and dynamic
  live state. Put it in the consuming workflow's always-read surface when every
  invocation needs it.
- If the skill mainly anchors reusable context or identity, classify it here even when another skill later uses the asset to create output.
- If the skill generates or mutates the asset itself, classify that generation path as tool/action and keep this skill as the asset reference.
- Session digests and Apple Notes are planning evidence only until promoted into source-backed references or provenance.

## Upstream Signals

- `mattpocock/skills`: vocabulary and domain-model skills improve output by naming exact concepts and rejected framings.
- `affaan-m/ECC`: brand and voice skills use source-backed reference packs and structured synthesis.
- `kepano/obsidian-skills`: syntax/reference skills benefit from compact main instructions and focused reference files.
- OpenAI curated skills: stack references, source maps, and selective section files keep large knowledge domains usable.
- Brand and database reference skills: source maps, asset locks, schema files, and refresh rules are the durable operating surface.

## Eval Prompts

| Prompt | Expected behavior |
| --- | --- |
| "Create a brand reference skill" | Chooses knowledge/reference/asset type, defines source authority, refresh rules, asset locks, examples, and anti-hallucination checks. |
| "Create a database schema reference skill" | Uses schema tables, relationships, query examples, and source refresh rules without adding fake execution steps. |
| "Create a mascot image generation skill" | Separates the reusable mascot reference from the tool/action generation workflow. |
| "Create a ticket skill that uses our squads" | Includes the complete canonical squad catalogue and aliases as runtime context, then validates the selected canonical value against live project metadata. |
