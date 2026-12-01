# Align on Behavior Before Building

Use this guide before creating a skill or changing a skill's observable behavior.
Agreement on how to build a skill is not agreement on what it should do. Settle the
second first, with the user, in terms of what the future agent will do and return.

## Choose the Ceremony

| Situation | Do |
| --- | --- |
| Typo, wording or link fix, or maintenance with no behavior change | Skip this guide |
| A fully specified new skill with no mutating or external access | Checkpoint: write the contract below in your reply, then continue unless a material ambiguity appears |
| Real ambiguity, broad tool access, external systems, or consequential actions | Review gate: present the contract and wait for approval before writing skill files |

An unattended run cannot answer questions. Use a Checkpoint, record each assumption in
the contract, and report the open decisions. Do not invent an approval.

## The Preflight Order

Run these in order, at the ceremony you chose above:

1. **Discover** what the request, the conversation and the closest existing skill already say.
2. **Check a skill is the right fix**, using
   [`justify-and-prune.md`](justify-and-prune.md). The tasks to test come from step 1.
3. **Write the contract**, with the gap from step 2 in its purpose.
4. **Get agreement.**

Step 2 needs the user's examples and step 3 needs step 2's result, so do not reorder them.

## Discover Before Asking

Read the request, the conversation, any examples or existing workflow the user gave, and
the closest existing skill. Then sort what you know:

| You find | Do |
| --- | --- |
| A requirement the user stated | Keep it. Do not ask again. |
| A requirement shown by an example | Extract it and show your reading |
| A low-risk default | Propose it and label it an assumption |
| Two plausible readings | Show both and what each changes in behavior |
| A missing requirement that changes behavior | Ask one focused question |
| An implementation detail such as file layout | Defer until the behavior is agreed |
| An unsafe or high-impact ambiguity | Resolve it before building |

When the user asks what is worth packaging, start with the work they selected,
even if they have no candidate in mind. Look for everyday requests, repeated
corrections, and manual workarounds. Capture the user's actual wording and the
observable miss or extra work. Separate recurrence you can point to from a
promising one-off. Say what method would change the outcome, inspect the closest
existing prompt or skill, and use the next preflight step to recommend where it
belongs. Return that recommendation and one realistic check per candidate.
If the user asked for ideas, finish with the shortlist and evidence.

A question belongs only if its answer would change the contract. Offer a recommended
answer with each question.

## The Contract

Write it in the user's domain words, before any talk of files, scripts or prompts. Keep
it to one page for a small skill.

1. **Purpose:** the problem, who has it, the outcome they want, and the repeated failure
   a no-skill baseline run shows (see [`justify-and-prune.md`](justify-and-prune.md)).
2. **Scope:** what the skill will do and what it will not do.
3. **Activation:** two or three requests that should trigger it, and two that should not.
4. **Expected behavior:** the main path, the decisions on it, and the branches.
5. **Expected result:** one realistic example of the final answer or artifact, labelled
   as an example and not a real result.
6. **Exceptions:** what happens when input is missing, evidence conflicts, a tool fails,
   or the task is out of scope.
7. **Acceptance scenarios:** Observable examples appropriate to the capability.
   Include a normal case, an exception case, and a case where the skill must not
   activate. Use Given/When/Then when useful; transformations may use input/output
   examples, and decisions may use tables. Use the format below when generating
   cases with the contract parser.
8. **Open decisions:** assumptions the user must confirm, each with your recommendation.

To use `contract_to_evals.py`, put scenarios under a `## Acceptance scenarios` heading in the contract. Give each one
a name and a tag, `normal`, `exception`, or `no-activation`, so a script can read it:

```text
Scenario: Failed run with complete evidence [normal]
Given a failed CI run with a trace and service logs available
When the user asks why it failed
Then the agent inspects the earliest failing step, cross-checks the logs,
  and reports the cause with evidence
And it does not treat each downstream error as a separate cause
```

Show proposed behavior as proposed. Never describe it as a capability that already
exists. When the flow has more than two branches, add a small Mermaid flowchart of the
decisions. Skip the diagram otherwise.

## Get Agreement

At a Review gate, ask the user to confirm or correct the contract. Accept corrections
one rule at a time. Update the contract first, then show which scenarios changed. Do not
rewrite the whole contract for one correction.

Show the contract as a page the user can scan. Write each of the eight parts under a `##`
heading of the same name in `authoring/specs/<plugin>/<skill>.md`, then run
`evaluate-skill/scripts/render_contract.py` on it. The page has a behavior map, a
scenario table, and the example result, and it lists any part you left out. Paste it
into your reply. The map is plain Mermaid and the table says the same thing, so it reads
in any host. Treat the page as a proposal, not a working skill. If `evaluate-skill` is
not installed, write the same page by hand: the parts as written, a scenario table with
the tag, Given, When and Then columns, and the example result in a quote.

Ask for approval only when the contract is new or has changed. If the user already
approved equivalent behavior, say so and continue.

Check readiness before building:

- The purpose and the expected benefit are clear.
- Included and excluded uses are understood.
- Activation and non-activation examples exist.
- The main path and its branches are described.
- The user has seen an example result.
- Failure and uncertainty behavior is defined.
- The scenarios can serve as acceptance tests.
- No open decision would change the skill materially.

## Hand Off to Building

Save the agreed contract at `authoring/specs/<plugin>/<skill>.md`. This is maintainer
evidence. Do not route it from `SKILL.md`. After the `skill` scaffold has created the
directory, `scripts/plugin_skills_scaffold.py contract <plugin>/<skill>` writes a skeleton with
the headings above; replace its placeholders with the agreed contract.

Then build the smallest skill that satisfies it. Derive eval cases from the acceptance
scenarios: the normal case, the exception case, and the non-activation case become cases
in `authoring/evals/<plugin>/<skill>/evals.json`. `evaluate-skill` has
`scripts/contract_to_evals.py` to draft them from the contract; without it, write one case
per scenario by hand. A maintainer still writes the literal prompt, the fixture, and the
checks. See
[`plugin-skill-workflow/evaluation/lightweight-evals.md`](plugin-skill-workflow/evaluation/lightweight-evals.md).

When the finished skill differs from the contract, say where and why. Do not change the
agreed scope or permissions silently.
