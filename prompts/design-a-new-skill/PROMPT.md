---
name: design-a-new-skill
description: Turn a recurring team task into a scoped agent skill and prove that it belongs in the plugin.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The recurring task, its owner or repository, and whether to design or build the skill.
skills:
  - skillkit:create-skill
---

{{request}}

Use `skillkit:create-skill` to inspect who already owns this job, then define
what the new skill would deliver, when it should activate, and what should
route elsewhere. If an existing route covers the job, identify the smallest
way to close the gap there. Start from how a person asks for the task and
write at least one realistic case that should trigger it and one that should
stay with the neighboring skill.

When I ask you to build it, place it in the repository that owns it, use its
existing package conventions, and verify the ready-to-use files and realistic
cases you can run. For a design-only request, give me the proposed file shape
and acceptance cases. If the creator route is unavailable, inspect the local
authoring conventions and state which parts of the workflow you could use.
