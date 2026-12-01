---
name: trial-a-community-skill
description: Find a community technique worth testing in an existing skill, then specify or run a bounded trial.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The task, source evidence, and whether to propose, verify, or apply changes.
skills:
  - skillkit:find-skills
  - skillkit:compare-skills
  - skillkit:adapt-skill
  - skillkit:evaluate-skill
---

{{request}}

Use `skillkit:find-skills` to locate a small set of inspectable sources if I
haven't supplied enough candidates. Use `skillkit:compare-skills` to judge them
on the same task. Treat a reported target gap as a hypothesis until you inspect
the target instructions or a run that demonstrates it. Give `skillkit:adapt-skill` the chosen source revision, the
target skill, and the one technique worth trying.

Use `skillkit:evaluate-skill` to compare the current and proposed guidance on
matched fixtures with and without the defect. Run the trial only when I ask
for it in a disposable fixture. Leave the
target checkout alone unless I ask for implementation. If a capability or
source is unavailable, use the evidence you have, name the missing step,
and leave its result open.
