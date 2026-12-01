---
name: find-skill-alternatives
description: Decide whether to reuse an existing agent skill, borrow a technique, or keep your current approach before writing something new.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The task or capability you need and the existing skill or repository to compare against, if any.
skills:
  - skillkit:find-skills
  - skillkit:compare-skills
---

{{request}}

Use `skillkit:find-skills` to check what we already have and shortlist the
closest alternatives. Favor candidates that address this task and have
inspectable sources. If discovery is unavailable, use the local sources or
links you can access and say how that limits the shortlist.

Use `skillkit:compare-skills` to read the finalists' instructions and relevant
helpers. Apply each approach to one representative case. If the comparison
skill is unavailable, say so and do a bounded manual comparison from the
sources you can inspect. Leave inaccessible claims unresolved.

Tell me what we already cover, what is worth borrowing, and what to skip.
Separate what the source suggests from what an observed run confirms.
Link the source behind each material recommendation, name where the change
would fit, and give one acceptance case that would distinguish it from what
we have now. Keep this a decision review. Inspect sources without installing
anything, executing upstream code, or changing the target.
