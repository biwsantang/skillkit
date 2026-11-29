---
provenance: original
reviewed: 2026-11-12
---

# Maintainer Guide

## Purpose and Boundaries

`adapt-skill` owns source-backed skill adaptation. `create-skill` retains
general creation and package maintenance; `evaluate-skill` owns standalone
behavioral evaluations. The source-backed and anti-overcompression references
were moved from `create-skill`, with additional lessons on host capabilities,
outcome traceability and evidence limits.

## Change Impact Map

Changes to source disposition, safety, host routing, or output evidence require
updating the runtime guide and the relevant evaluation cases. Validate the
installed skill references and rerun appropriate behavioral and security checks.

## Discovery Contract

Route named upstream skill or repository adaptation here. Route ordinary skill
maintenance to `create-skill`, independent evaluations to `evaluate-skill`,
and unrelated component discovery to its appropriate owner.

## Provenance

### Sources

- No external or prior source skill material: this guide was authored in an organisation-internal marketplace from its own `create-skill` references. Its commit history and evidence files were not carried over.

### Adaptation

The source-backed workflow moves into this skill with its anti-overcompression
guide. The outcome matrix, host fallback, and evidence distinctions are added
from earlier adaptation work. General maintenance remains in `create-skill`.

## Evaluation Plan

Hypothesis: a distinct route improves discovery without removing source fidelity
or duplicating general creation. Compare explicit and natural source-adaptation
requests with a baseline and include ordinary component discovery as a negative.
Check self-contained references and report host and behavioral evidence limits.
The cases in `evals/evals.json` are authored cases, not results. A separate
two-source synthetic comparison is recorded in `evidence/initial-evaluation.md`.
Roll back the new skill and restore the source-backed route to `create-skill`
if this split causes regressions.

## Review Status

Reassess source fidelity, route overlap, and host boundaries when the workflow
or source basis changes. See `evidence/security-review.md` for bounded review.
