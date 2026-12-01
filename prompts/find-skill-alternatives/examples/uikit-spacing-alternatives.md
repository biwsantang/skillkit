---
title: "What to borrow for UIKit spacing"
arguments:
  request: "Before I add another spacing skill, check what UIKit already covers. Find the closest public alternatives, read how they actually work, and tell me which technique is worth adding, where it would fit, and how we’d test it."
---

Keep this in UIKit’s `spacing` skill. Add separate guides for **icon centers,
label starts, and control edges** in repeated rows. Those roles can align to
different guides without making the layout look inconsistent.

UIKit already proposes nearby grid edges, compares action bottoms in
equal-height cards, and checks whether side-label form controls share a start
line. The [Northstar capture](../assets/northstar-before-guides.png) shows
why geometry needs context. Its [recorded measurements](../assets/northstar-alignment-metrics.json)
put the accidental grid drift at 5.33 CSS px and the intentional inset at
6 px. A rule based on distance alone could flag both.

| Rank | Alternative | What I’d take |
| --- | --- | --- |
| 1 | [Gridlines probe](https://github.com/pritamux/gridlines/blob/ae393199f0adcc1e09fec3f916444b03bf721d15/skills/gridlines/probe.js) | Measure text, icons, and control boxes as separate roles. Use project-declared guides first and check the rendered result before treating an inferred guide as a defect. |
| 2 | [UI UX Audit edge checks](https://github.com/EnchStyle/ui-ux-audit-skill/blob/6a41b7378a07974779ce1ab218ae8d1908d3115f/ui-ux-audit/scripts/uicheck.py#L299) | Limit comparisons to related containers. Keep UIKit’s own judgment about which offsets matter instead of importing the audit’s fixed near-miss band. |
| 3 | [Renderlint E2E](https://github.com/ngocanhnckh/renderlint/blob/18bfa1487dc5de48631cf6b77520129220adac51/skills/renderlint-e2e/SKILL.md) | Reuse a test that already opens the menu or dialog you want to inspect. Its overlap checks do not establish a shared alignment guide. |

Start with a note in `spacing/references/guides.md` and a repeated-toolbar
fixture. Give the reviewer the toolbar region without naming the shifted row.
One label is **3 px** off the intended start line. Two different-sized icons
share the same center, and one control has a documented inset. The check
should find the label, give its signed difference and guide, and accept the
other two. Add geometry automation to UIKit’s existing guide helper once the
fixture distinguishes those cases.

This recommendation comes from source inspection and existing fixture
measurements. Upstream code and the proposed toolbar check were not run.
