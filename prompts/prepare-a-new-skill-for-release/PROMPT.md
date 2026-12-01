---
name: prepare-a-new-skill-for-release
description: Build or design a new skill and get the package ready for a static publication review.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The task, source evidence, and whether to propose, verify, or apply changes.
skills:
  - skillkit:create-skill
  - skillkit:review-security
---

{{request}}

Use `skillkit:create-skill` to find the package owner, define what the new
skill should do, and build only within my requested scope. Give
`skillkit:review-security` the package or design, its proposed tools or hooks,
and where data can go. Inspect it statically. Surface any blockers and the
evidence required for a release decision.

If a package or review capability is missing, explain which checks you could
perform and which remain open. Do not install, enable, or publish anything.
