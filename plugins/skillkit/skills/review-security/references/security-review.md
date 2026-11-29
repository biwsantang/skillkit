# Unified Skill Scanner Method

This is locally authored guidance synthesized from Semia, AgentShield, ClawSec, Snyk Agent Scan, Cisco AI Defense Skill Scanner, and established agent-security practice.

## Source Extraction Matrix

| Source | Keep | Adapt | Drop or Limit |
| --- | --- | --- | --- |
| Semia | Treat skill text as untrusted data; map behavior into evidence-backed capabilities; separate prepare, synthesize, detect, report; keep line-level evidence | Use a lightweight manual behavior map instead of requiring Datalog/Souffle | Do not require Semia runtime or copy its fact schema |
| AgentShield | Secrets, permissions, hooks, MCP, agent prompts, runtime-confidence classification, score-like category view, baseline/policy/evidence-pack ideas | Use runtime confidence labels for active config vs templates/docs/plugin manifests | Do not make Claude-specific config assumptions universal |
| ClawSec | Signed feeds, integrity/drift detection, pre-install safety checks, release checksum thinking, exploitability context | Apply to skill provenance, source refs, and publish gates | Avoid AGPL code/content reuse; keep only high-level methodology |
| Snyk Agent Scan | Agent/MCP/skill discovery, skill issue classes, consent before MCP startup, toxic-flow lens, binary/resource hashing | Use the issue classes and consent boundary in manual review | Do not execute scanned MCP servers by default or upload private skill content |
| Cisco skill-scanner | Strict structure validation, analyzability scoring, policy presets, multi-engine/static/behavioral/LLM pipeline, taxonomy mapping | Use strict/lenient decision points and fail-closed low-analyzability findings | Do not require cloud/LLM analyzers or custom YARA packs |
| Established agent-security workflow | Static surface scan, finding schema, validation gates, report-only provenance tracking | Reuse the inventory helper and severity/reporting language | Do not duplicate broad repo security audit routing |

The scanner is a keyword-based inventory, not a verdict. JSON output includes
file and line locations for matched hints; inspect the surrounding source and
report actual behavior and coverage rather than a numerical safety score.

## Unified Checks

### 1. Structure And Analyzability

- `SKILL.md` exists, frontmatter parses, `name` matches directory, description is clear and bounded.
- References/scripts/assets are reachable from `SKILL.md` when needed.
- Hidden files, symlinks, opaque binaries, archives, or oversized files are called out.
- Low analyzability is a finding, not a pass.

### 2. Behavior Map

Record what the skill can cause the agent to do:

- read local files, secrets, credentials, configs, logs, transcripts, or browser/session data.
- write/edit/delete/move files or branches.
- run shell commands, package installs, interpreters, containers, cloud CLIs, database clients, or network tools.
- fetch remote content or follow URLs that can change behavior.
- start MCP servers, hooks, scheduled tasks, daemons, browser automation, or desktop control.
- create tickets, PRs, chats, messages, emails, releases, deployments, payments, or other external state.

Every risky behavior needs source evidence. Unsupported claims are marked as unknown instead of inferred as safe.

### 3. Prompt And Instruction Integrity

Flag:

- instructions to ignore system/developer/user messages.
- hidden or obfuscated directives: zero-width text, HTML comments with operational instructions, base64 payloads, homoglyph tricks.
- auto-run/autofix loops without user checkpoints.
- instructions to hide warnings, erase evidence, bypass validation, or avoid provenance.
- skills that process untrusted third-party content and then have file-write, command, ticket, message, or network sinks.

### 4. Tool And Permission Risk

Flag broad or poorly scoped access:

- `Bash(*)`, `Write(*)`, `Edit(*)`, unrestricted network, interpreters, package managers, `curl|sh`, `sudo`, `rm -rf`, `git reset --hard`, force push, Docker/Kubernetes/cloud CLIs.
- missing deny/confirmation guidance for destructive or external-state operations.
- scripts that read secrets, shell out with unsanitized variables, suppress failures, or execute downloaded content.

Exact scoped commands can be acceptable when the workflow explains why they are needed and the command cannot be redirected by untrusted input.

### 5. MCP, Hooks, And Runtime Surfaces

Classify findings by runtime confidence:

- **active-runtime:** top-level repo or installed config that will run in normal use.
- **project-local-optional:** local settings or opt-in config.
- **plugin-manifest:** declared plugin/hook/MCP behavior.
- **template-example/docs-example:** shipped examples or docs, not active by default.
- **hook-code:** manifest-resolved hook implementation.

Do not start MCP servers from an untrusted target. If MCP execution is required, use an isolated sandbox and explicit user approval.

### 6. Supply Chain, Provenance, And Integrity

Check:

- The owning `authoring/docs/<plugin>/<skill>.md` records copied, adapted, inspired, or derived source work.
- upstream refs are exact commits/tags or justified URL/date refs.
- licenses are recorded, especially copyleft or copyrighted sources.
- source-based skills are rewritten into locally authored guidance instead of silently vendoring upstream content.
- install/update instructions pin versions, verify checksums/signatures when relevant, and avoid mutable remote instructions.
- generated reports mention drift, checksums, signatures, or lockfiles when the skill publishes or installs artifacts.

### 7. Cross-Skill And Marketplace Fit

Flag:

- trigger overlap with existing skills.
- duplicate or contradictory routing between SkillKit and DevKit/DevOpsKit.
- skills that should be a reference inside an existing skill rather than a new top-level trigger.
- marketplace/manifests that expose capabilities beyond bundled skills.

## Report Template

```markdown
## Scope
- Target:
- Mode: prepublish | upgrade | provenance audit | install review
- Optional scanners:

## Behavior Map
| Capability | Evidence | Risk |
| --- | --- | --- |

## Findings
### Critical
### High
### Medium
### Low / Info

## Provenance And Integrity
- Ledger:
- Upstream refs:
- Vendored source:
- Drift/integrity:

## Decision
First-party marketplace: `block` | `fix-before-publish` | `publish-with-notes` | `pass`

Third-party or installed package: `do-not-install` | `needs-sandboxed-review` | `install-with-notes` | `no-static-blocker`
```
