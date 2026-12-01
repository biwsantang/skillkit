---
name: fix-a-skill-misfire
description: Fix a repeated trigger, behavior, or output problem in an agent skill without broadening its scope by accident.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The skill, the request or evidence that exposed the failure, and the requested scope of the fix.
skills:
  - skillkit:improve-skill
---

{{request}}

Use `skillkit:improve-skill` to trace the problem to the description, a
decision in the instructions, a missing capability, or another cause supported
by the evidence. Keep the behavior people already rely on. Show what changes in
the smallest useful revision and how you would catch the original failure and
an adjacent regression.

If edits are requested, apply the fix and run the applicable checks. For a
review only, give me the concrete replacement or removal and the cases it
needs to pass. If the improvement route is unavailable, inspect the skill and
existing evidence directly and make clear which checks are still needed.
