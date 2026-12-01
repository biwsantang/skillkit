---
schema: plugin-maintainer/v1
lifecycle: active
provenance: adapted
reviewed: 2026-11-28
---

# Skillkit maintainer guide

Skillkit is distributed as one complete plugin. Its seven routes may share files
within that plugin; copying a child skill alone is not a supported installation.
A route must still handle an unavailable optional peer route without inventing
its outcome. Runtime files stay inside the plugin; contracts, cases, and evidence
stay in the repository's `authoring/` tree.

| Route | Primary owner |
| --- | --- |
| `create-skill` | Create a skill or plugin; design package-wide contracts. |
| `improve-skill` | Review, improve, restructure, or retire an existing skill or plugin. |
| `find-skills` | Produce a ranked shortlist of existing skills for a task. |
| `compare-skills` | Inspect named options and recommend what to keep, adapt, or skip. |
| `adapt-skill` | Selectively adapt upstream mechanisms with provenance and safety. |
| `evaluate-skill` | Independently assess behavior, selection, and comparisons. |
| `review-security` | Statically review an agent package without executing its target. |

The plugin's supported composition is declared in
`authoring/specs/skillkit/composition.json`. Cases in
`authoring/evals/skillkit/` are authored scenarios, not proof of execution.
Run the configured composition checks, offline links, and relevant tests after
changes. Assess behavior and security independently when material risk warrants
it; report missing or inconclusive evidence instead of assuming a pass.

## Evidence and limitations

Earlier four-skill baseline suites contain 12 cases; the improvement route now
has its own cases. The improvement pilot is recorded in
`authoring/results/skillkit/improve-skill/2026-11-28-visual-routing-pilot.md`.
Its candidate/baseline comparison was inconclusive; explicit-invocation probes
observed reference reads but did not establish automatic routing reliability.
The evaluator reports practical artifact outcomes separately from skill selection,
comparison limits, and unverified isolation. See the evaluator guide for details.

Package identity, marketplace manifests, skill routes, documentation, tests,
and versioned evidence must be reviewed together for membership changes. The
Python distribution, plugin, and GitHub actions are separate release surfaces;
their versions need not be equal. Run security review for scripts, hooks, MCP,
permissions, credentials, external execution, or provenance changes.

## Origin

Adapted from an organisation-internal marketplace and generalised for both
Codex and Claude. The design drew on OpenAI and Anthropic skill documentation,
the Agent Skills specification and evaluation guidance. Child maintainer guides
record more detailed sources and historical assumptions. Prior inline
`maintainer/` paths in older historical documents predate the move to
`authoring/` and are not current runtime paths.
