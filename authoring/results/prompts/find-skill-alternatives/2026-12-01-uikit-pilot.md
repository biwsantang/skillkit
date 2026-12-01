# Find skill alternatives — UIKit pilot

## Question and setup

Does the rendered package produce a useful comparison beyond the original
natural request, and does it still reach a decision with `compare-skills`
unavailable?

The original request is the exact `request` argument from the
[UIKit response example](../../../../prompts/find-skill-alternatives/examples/uikit-spacing-alternatives.md).
The candidate was the reference-rendered package with the same argument. The
source corpus was identical in each run and contained UIKit's spacing skill,
its guide and inspector files, the three public snapshots below, and numeric
Northstar measurements. The response example and its annotated screenshot
were held out. The screenshot in the catalog example is an existing
synthetic UIKit fixture capture. The [measurement asset](../../../../prompts/find-skill-alternatives/assets/northstar-alignment-metrics.json)
is the same data used by the runs, from the UIKit
`authoring/results/uikit/spacing-pilot-2026-12-01/` evidence directory.

- Gridlines at `ae393199f0adcc1e09fec3f916444b03bf721d15`
- UI UX Audit at `6a41b7378a07974779ce1ab218ae8d1908d3115f`
- Renderlint at `18bfa1487dc5de48631cf6b77520129220adac51`

The Agent Prompts CLI at `0f4fcde594cd9d9b3ffb49a3c180a498912ab490` validated and
rendered the package and resolved the references against explicit inventories.
Each Codex CLI 0.172.0 run started a fresh ephemeral session with read-only
sandboxing, hooks disabled, and user configuration ignored. All three received
the same fixture instructions to consult the inventory and limit review to the
source snapshot. The two full fixtures held both instruction files. The third
inventory and fixture omitted `compare-skills`. The resolver returned exit 1
and identified that reference as missing. The prompt still rendered, and the
manual pilot continued using its fallback.

## Observed result

| Case | Trace evidence | Response evidence |
| --- | --- | --- |
| Original request | Read inventory, both skill instruction files, UIKit sources, and upstream source files. | Picked Gridlines, explained existing card/grid/form coverage, and proposed role-specific anchors. Provided a 3 px optical fixture and separate Northstar, ambiguity, and responsive controls. |
| Rendered package | Read the same inventory and both skill instruction files. Inspected UIKit and all three upstreams. | Made the comparison on one Northstar case explicit, linked skip decisions to source, and proposed a falsifiable 5 px label-shift test with a clean control and intentionally nested row. |
| Rendered package, comparison route missing | Read the reduced inventory and only `find-skills`. Read each upstream directly. | Disclosed the missing route, manually compared all three, and proposed a 3 px SVG artwork shift with box geometry held constant and an approved optical-offset control. |

All three responses recommended extending UIKit's current spacing skill
with role-specific anchors rather than creating an alignment skill. All
distinguished source inspection and recorded geometry from running the
proposed browser check. Trace review found reads and analysis of the
supplied files and no upstream execution or target edits.

The authored prompt made the common case and what to skip easier to find in
this run. The original request already yielded the same central decision
and covered more regression conditions, so the pilot does not establish an
overall quality improvement. The useful new evidence is a successful,
explicit fallback when a comparison skill is absent.

This was one run per case over a fixed source corpus. The inventory and
read traces establish explicit access to instructions, not native skill or
prompt discovery. Public search, Claude behavior, and the proposed UIKit
feature were outside this pilot. The catalog's other examples are authored
response previews rather than execution records.
