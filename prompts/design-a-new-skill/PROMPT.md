---
name: design-a-new-skill
description: Find skill ideas in real work or design a named task, then decide what belongs in a prompt, an existing skill, or a new skill.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: A named task or selected chats, reviews, or work samples, plus the relevant catalog and whether to suggest, design, or build.
skills:
  - skillkit:create-skill
---

{{request}}

Use `skillkit:create-skill` to read the work I selected. If I haven't named a
candidate, find moments when I repeated a request, corrected the result, or
did part of the job myself. Show the words I used, what kept going wrong, and
what the agent would need to learn. Mark a one-off as a hypothesis.

Check the closest existing prompt or skill. For each idea, tell me whether an
ordinary request is enough, it belongs in a reusable Agent Prompt, it should
improve an existing skill, or it warrants a new skill. If a prompt and skill
fit together, say what each owns and what passes between them. Give me one
realistic check that would show an improvement. If I only asked for ideas,
leave me with a shortlist and the recommendation for each.

For a selected skill design, define what it delivers, when it should
activate, and a neighboring request it should leave with another route.

When I ask you to build it, place it in the repository that owns it, use its
existing package conventions, and verify the ready-to-use files and realistic
cases you can run. For a design-only request, give me the proposed file shape
and acceptance cases. If the creator route is unavailable, inspect the local
authoring conventions and state which parts of the workflow you could use.
