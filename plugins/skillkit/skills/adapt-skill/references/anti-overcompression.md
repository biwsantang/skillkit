# Anti-Overcompression Rubric

Use this for broad upgrades, 3+ upstream sources, "best of both worlds" requests,
or any user concern that a skill became too generic.

## Failure Pattern

Overcompression usually happens when the final skill is structurally valid but
does not change future agent behavior much. Common signs:

- upstreams are grouped into broad labels before their distinct mechanics are
  captured.
- `SKILL.md` is compact and the references are also compact, leaving no deep
  runtime guidance.
- provenance proves reading happened, but the loaded skill cannot tell an agent
  what to inspect, decide, change, avoid, or verify.
- evaluator prompts pass because the skill gives plausible advice, not because
  source-specific behavior survived.
- legal caution against copying source prose turns into loss of useful examples,
  thresholds, workflows, or red flags that could have been rewritten.

## Preserve Behavior, Not Bulk

For each useful upstream, preserve at least one concrete behavior-changing
contribution. For strong sources, preserve 3-7. Use original repository wording, but
keep the operational shape:

- Trigger: when should this source's idea activate?
- Inspection: what files, artifacts, UI states, docs, examples, or user inputs
  must the agent examine?
- Decision rule: what tradeoff or gate does the source teach?
- Action: what should the agent create, edit, reject, ask, or defer?
- Verification: how does the agent know the result improved?
- Anti-pattern: what tempting generic output should the agent avoid?

If a source has no standout value after reading, say that explicitly in
provenance or PR notes instead of silently flattening it into a group.

## Main Skill vs References

Keep the public `SKILL.md` small when possible, but do not make the whole skill
small by accident.

- Put routing, mandatory first steps, and non-negotiable rules in `SKILL.md`.
- Put source-derived playbooks in selectively loaded references.
- Put reviewer-visible source mapping in `source-patterns.md`,
  `authoring/results/<plugin>/<skill>/source-extraction.md`, provenance, or PR notes.
- Prefer 600-1200 word references when the source set is rich and runtime
  behavior would otherwise become a checklist of generic nouns.
- Split references by mode only when that helps selective loading. Do not split
  so far that each file loses the full workflow.

## Runtime Usefulness Check

Before committing, open the skill as a future agent would and answer:

- What will the agent do differently after loading this skill?
- Which source-specific rules are actually available at runtime?
- Does every major source map to a behavior, reference section, provenance note,
  or explicit "dropped because..." rationale?
- Are there concrete examples, red flags, states, or acceptance checks where the
  source relied on practical judgment?
- Could a reviewer identify the lost source if one reference file were deleted?

If the answer is mostly "it reminds the agent to be thoughtful", the skill is
still overcompressed.

## Lightweight Behavior Delta

For broad synthesis PRs, add at least one reviewer note or eval prompt that
checks behavior delta:

- Before: what generic output would an agent likely produce without this source?
- After: what specific inspection, decision, or edit should the new skill cause?
- Evidence: where in `SKILL.md`, references, provenance, or PR notes is that
  behavior preserved?

This does not require a large eval harness. It does require proving that the
skill is more than a valid folder with agreeable guidance.
