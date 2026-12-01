---
name: verify-a-skill-change
description: Decide whether a changed skill produces a better result on realistic requests and whether it is ready to ship.
license: Apache-2.0
metadata:
  agent-prompts-version: "0.1"
arguments:
  - name: request
    description: The changed skill, desired behavior, baseline or evidence, and hosts or fixtures to evaluate.
skills:
  - skillkit:evaluate-skill
---

{{request}}

Use `skillkit:evaluate-skill` to turn the desired behavior into an observable
case and choose a suitable baseline. Keep the request, fixture, and host
conditions comparable. Run the authorized cases with the available harness
and check what the agent actually read, did, and produced. For evidence-only
review, keep the recorded host as the comparison target unless I specify a
different one. Separate input delivery, input inspection, skill selection,
mechanical checks, and quality. Missing trace evidence leaves a claim unknown.

Tell me which decisions the evidence supports. For an inconclusive result,
name the missing evidence and the smallest repeat that would resolve it.
If evaluation tooling or a host is unavailable, review the evidence you have
and clearly identify the unrun cases.
