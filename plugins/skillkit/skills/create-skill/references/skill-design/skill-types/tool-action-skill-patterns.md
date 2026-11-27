# Tool And Action Skill Patterns

Use this reference when a skill's main value is execution: commands, scripts, MCP tools, hooks, file-format edits, generated artifacts, or external-state actions.

## Core Shape

Tool/action skills should make the reliable execution path explicit. Include
the parts relevant to the action; do not scaffold seven empty headings for a
single safe command. External writes and fragile operations need the stronger
gates named below:

1. `Purpose`: action performed and boundary of authority.
2. `Input Requirements`: required arguments, files, credentials, environment, and assumptions.
3. `Tools Or Scripts`: exact commands, scripts, MCP calls, or hook surfaces and when to use each one.
4. `Output Contract`: expected files, records, schemas, links, comments, or state changes.
5. `Verification Checkpoints`: what to inspect after material actions before continuing.
6. `Failure Handling`: missing input, stale auth, partial output, parse failure, retry limit, rollback, or stop condition.
7. `References And Assets`: templates, fixtures, schemas, or examples loaded only when needed.

## Detailed Anatomies Under This Type

| Detailed anatomy | Use inside tool/action type when |
| --- | --- |
| Deterministic tool skill | Scripts or command sequences are the reliable path. |
| File-format/syntax skill | The action creates or edits structured content with validation rules. |
| Command wrapper/router | A tiny command invokes one or more skills without duplicating full bodies. |
| Hook-bearing plugin | Runtime hooks inject context, warn, or write state. |
| Command/tool hook plugin | Hook behavior reacts to tool calls or event payloads. |
| Security-sensitive runtime plugin | Hooks, MCP, installers, broad permissions, external execution, or credential-adjacent logic are present. |
| Artifact generation skill | The skill creates a durable output such as a deck, HTML tool, report, test, or catalog file. |

## SOTA Pattern Rules

- Scripts need input/output contracts, not just command names.
- Every external-state action needs a preview, dry-run, confirmation, or explicit safety boundary when risk is meaningful.
- Async work should use trigger, poll, retrieve, and summarize rather than pretending one command is enough.
- Generated artifacts must have validation checks for existence, format, placeholders, required sections, and linked assets.
- Hooks must be quiet on irrelevant events and validate both runtime-root variables.
- If an asset skill mainly creates or changes an artifact, classify it as tool/action even when it uses knowledge references.
- Use `review-security` for pre-publish review when tools touch hooks, MCP, installers, broad permissions, secrets, or external execution.

## Upstream Signals

- `alirezarezvani/claude-skills`: deterministic skills need dispatcher modes, scripts, adapters, and verification checkpoints.
- `kepano/obsidian-skills`: file-format skills work best with focused syntax references and examples.
- `gstack`: templates and generated runtime helpers should be explicit operating artifacts, not buried in prose.
- OpenAI and Anthropic creator skills: progressive disclosure works when scripts/templates/assets are kept reachable from the main skill.
- Internal hook patterns: hook plugins require matcher scope, defensive parsing, output contracts, validation, and security review.

## Eval Prompts

| Prompt | Expected behavior |
| --- | --- |
| "Create a skill that runs a script, parses output, and handles failures" | Chooses tool/action type, defines inputs, exact command path, output contract, verification checkpoints, and failure handling. |
| "Create a tool skill for querying logs with a script" | Requires auth/environment checks, query arguments, parseable output, and stale-credential handling. |
| "Create a PPTX skill" | Classifies as tool/action artifact generation with template/assets references, not pure knowledge. |
