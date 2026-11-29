# Visual Design and Review

Use a visual when it helps the user and author answer a concrete design or
verification question. Integrate it into the current task, not a separate
mandatory visualization phase. Keep simple changes concise. For substantial
plugin design, show the relevant user journey and capability ownership before
settling boundaries; use a compact table if a diagram adds no clarity.

| Decision | Useful view |
| --- | --- |
| Domain and plugin ownership | Context map or capability-to-owner table |
| User outcome across skills | Journey, sequence or labeled flow |
| Stateful behavior and recovery | State diagram and transition guards |
| Existing skill change | Before/after behavior table and affected consumers |
| Shared inputs and outputs | Labeled producer/consumer diagram or table |
| Evaluation readiness | Requirement-to-case-to-result table |
| Package placement | Folder tree |

Choose the smallest view that answers the question. Label ownership, data flow,
required dependencies and optional suggestions rather than using ambiguous
arrows. Separate current, proposed and inferred behavior. Link claims to
available source or trace evidence and mark assumptions or missing information.
Do not infer a passing integration from a diagram or a declared case.

For coverage, distinguish **designed** (an owner is declared), **case written**,
and **verified** (a specific run passed). Also show failures, not-run and
inconclusive cases. Do not invent scores, dates, relationships or baselines.
When Mermaid is useful, include a plain-text or table equivalent so the result
remains understandable without a renderer. Mark examples illustrative.

For exploratory work, a human-authored diagram may clarify an undecided design;
record the accepted decision in the appropriate source specification. Once
structured data exists, derive views from that source where practical instead
of maintaining a second authoritative graph. Keep design material and chosen
review evidence in the repository's authoring area, outside runtime packages;
put a diagram in a runtime skill only if the agent needs it for the task.

The existing `render_workflow.py` shows declared composition as Mermaid and a
table. `render_contract.py` renders supported acceptance scenarios. These are
review aids, not host orchestration, execution evidence, or general-purpose
coverage tools. Where they cannot express the question, make a small view by
hand, cite its source and report its limits.
