---
name: adapt-an-upstream-technique
description: Borrow a specific useful technique from a known upstream skill and fit it to the skill that already owns the job.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The upstream source, the target skill, what caught your attention, and whether to propose or apply changes.
skills:
  - skillkit:adapt-skill
---

{{request}}

Use `skillkit:adapt-skill` to trace the selected technique to the upstream
instructions and the code, rubric, or example that makes it work. Pin the
source and check its license. Check the target helper before claiming a gap.
Show what transfers, what the target already does, and its limits. Preserve local conventions
and keep copied material within its license terms.

Give the target file or behavior and an acceptance case with a valid control.
If you offer a runnable fixture, check its shape against the target input
contract and verify any expected geometry. Label excerpts as excerpts.
Apply and verify the adaptation when requested. If the adaptation route or
upstream is unavailable, identify the gap and work from the evidence you can
inspect. Leave unverified source behavior and copying rights unresolved.
