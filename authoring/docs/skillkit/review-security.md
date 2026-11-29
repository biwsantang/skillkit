---
provenance: adapted
reviewed: 2026-09-24
---

# Maintainer Guide

> Maintainer-only evidence. Do not route this file from `SKILL.md`.

## Purpose and Boundaries

- Skill: `skillkit/review-security`
- Type: `workflow` — static first-party prepublish and third-party agent-runtime security gate.
- Purpose: Inspect marketplace and third-party agent skill/plugin packages before publishing or installing, then issue an evidence-backed publish or install decision covering behavior, permissions, scripts, hooks, MCP, provenance, integrity, and excessive agency.
- Boundary: Broad repository/application audits and focused cloud/IaC audits belong to the repository's own security-audit skills, not this static skill/plugin review.

## Change Impact Map

| Material change | Update here | Update in runtime | Validate |
| --- | --- | --- | --- |
| Discovery, description, or public routing | Discovery Contract | `SKILL.md`, Skillkit manifests, README, prompt library, and Skillkit references | Positive, natural, and adjacent-negative prompts |
| Publish-review boundary, safety, or evidence rules | Evaluation Plan | `SKILL.md`, `references/security-review.md`, task-local scanner, and provenance | Static-review and no-execution checks |
| External source basis | Provenance and source retention | This maintainer guide | Confirm exact source references and run repository validation |

## Discovery Contract

| Type | Prompt | Expected routing | Runtime proof |
| --- | --- | --- | --- |
| Direct positive | "Use review-security before publishing this plugin." | Load this skill | `SKILL.md` description and workflow |
| Natural positive | "Security-review these skill and manifest changes before release." | Load this first-party gate | Marketplace path and publish-decision output |
| Implicit positive | "This marketplace PR adds a hook and MCP configuration; can it ship?" | Statically inspect the change and return a publish decision | Behavior map, review reference, and optional scanner section |
| Natural positive | "Audit this skill from a third-party repository before installing it." | Statically inspect it and return an install decision | Third-party trust boundary |
| Adjacent negative | "Security audit this service and its Terraform changes." | Route to DevKit/DevOpsKit specialists | Broad-repository boundary |
| Over-trigger check | "Make this plugin better." | Ask for intended work; do not claim a security review without a publish/security target. | Narrow trigger description |

## Evaluation Plan

- Change under test: Merge first-party marketplace and third-party agent-runtime static review into the single SkillKit entrypoint.
- Baseline: The previous split duplicated static inspection behavior and made users choose a plugin based on source origin before beginning a review.
- Rollback: Restore the separate agent-runtime entrypoint and its scanner routing together with the SkillKit manifest/docs/routes.
- Naming change under test: `review-security` replaces `skill-security` without merging the static trust gate into `create-skill`. Direct, natural, and adjacent-negative cases live in `maintainer/evals/evals.json`; they have not yet been run or graded.

| Prompt | Expected behavior | Evidence |
| --- | --- | --- |
| "Review this marketplace plugin's hooks, MCP, scripts, and provenance before publishing." | Builds a static behavior map, does not execute untrusted content, and returns `block`, `fix-before-publish`, `publish-with-notes`, or `pass`. | `SKILL.md` and `references/security-review.md` |
| "Audit this installed third-party agent plugin." | Performs static inspection only and returns an install decision. | Trust-boundary classification and no-execution rule |
| "Audit this repo's API and Kubernetes changes." | Does not claim an application audit; routes to DevKit/DevOpsKit. | Explicit boundary and handoff |
| "Can this skill PR ship?" | Preserves provenance/integrity checks and the publish-decision contract. | Workflow and output section |
| Fresh natural-language variant | Finds the first-party prepublish route without relying on the retired command ID. | Description, manifests, README, and prompt-library alignment |

### Validation Results

- Historical validation run: 2026-07-21 — the repository validator exited 0; it reported 85 passed, 0 failed, and 37 pre-existing token-limit warnings.
- Required command: `skill-quality check`.

## Provenance

### Sources

- [Semia](https://github.com/berabuddies/Semia) at `commit: 379bc25fe99833eb185efe56a38fe15f0235799c` — evidence-backed behavior mapping and static risk categories.
- [AgentShield](https://github.com/affaan-m/agentshield) at `commit: 25d91f0002214c408da4ceaac7def20bad40ca10` — analyzable skill and configuration review patterns.
- [ClawSec](https://github.com/prompt-security/clawsec) at `commit: f937384104506929fc86f880b4499f6bd3d84283` — integrity and advisory concepts, used only at a methodology level.
- [Snyk Agent Scan](https://github.com/snyk/agent-scan) at `commit: 4064cceadf35f4ccc1c40cb33e05eef69da6fc55` and [Cisco AI Defense Skill Scanner](https://github.com/cisco-ai-defense/skill-scanner) at `commit: ff708ea00fd401640112c138711c5c36ff4992a0` — optional static scanner coverage.
- An organisation-internal agent-security workflow (not published; history not carried over) — third-party agent-runtime trust boundary, static scanner, and no-execution rule merged into this skill.

### Adaptation

- Rewrote scanner patterns as a static marketplace and third-party agent-runtime review workflow; the skill does not vendor third-party scanner code or rule packs.
- Merged the previous third-party agent-package trust boundary into this entrypoint while keeping broad application and repository audits outside it.
- Made optional scanners supplementary evidence only and retained the no-execution rule for untrusted content.
- Kept the locally authored static inventory helper inside this skill so it remains available when the child skill is installed separately from its plugin; the helper scans task-local references and reports symlinks without reading through them.

## Review Status

- Last reviewed: 2026-09-24 for the action-name route and independent security boundary.
- Next review: revise after any change to prepublish scope, scanner integration, or security gate output contract.
