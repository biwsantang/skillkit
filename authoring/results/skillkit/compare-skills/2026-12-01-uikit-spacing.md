# UIKit spacing and alignment adoption pilot

The target is the existing UIKit spacing skill. The pilot covers blind
discovery of likely guides, evidence for genuine alignment defects, and a
focused adaptation proposal. The UIKit checkout was read-only.

## Find skills

Search terms combined spacing and alignment with guide lines, edge near misses,
and rendered layout analysis. Local UIKit was the baseline. Public candidates
were checked against their own repositories. Rankings favor fit and
inspectable behavior over popularity. This is a scoped shortlist rather than
an ecosystem census.

| Rank | Candidate and inspected source | Fit and limits |
| --- | --- | --- |
| 1 | [Gridlines skill](https://github.com/pritamux/gridlines/blob/ae393199f0adcc1e09fec3f916444b03bf721d15/skills/gridlines/SKILL.md), [probe](https://github.com/pritamux/gridlines/blob/ae393199f0adcc1e09fec3f916444b03bf721d15/skills/gridlines/probe.js), MIT | Closest fit. Separates box edges, icon centers, and text anchors in repeated rows and draws guides. Infers groups, so some misses need visual confirmation. |
| 2 | [UI UX Audit skill](https://github.com/EnchStyle/ui-ux-audit-skill/blob/6a41b7378a07974779ce1ab218ae8d1908d3115f/ui-ux-audit/SKILL.md), [alignment rules](https://github.com/EnchStyle/ui-ux-audit-skill/blob/6a41b7378a07974779ce1ab218ae8d1908d3115f/ui-ux-audit/references/alignment-consistency.md), [uicheck implementation](https://github.com/EnchStyle/ui-ux-audit-skill/blob/6a41b7378a07974779ce1ab218ae8d1908d3115f/ui-ux-audit/scripts/uicheck.py), MIT | Groups near misses by enclosing box before comparing edges. Current rule rounds coordinates and assumes a 2–6 px window and a group of at least three references. |
| 3 | [Renderlint E2E skill](https://github.com/ngocanhnckh/renderlint/blob/18bfa1487dc5de48631cf6b77520129220adac51/skills/renderlint-e2e/SKILL.md), [overlap rules](https://github.com/ngocanhnckh/renderlint/blob/18bfa1487dc5de48631cf6b77520129220adac51/src/analyzer/rules/overlap.js), MIT | Valuable state and viewport test pattern. Its overlap rules answer collision questions and have a different contract from detecting intended alignment. |

## Compare on the same task

The Northstar case asks an agent to find two issues without being given
selectors: the previous capture measured a 5.328 CSS px grid-edge difference
and a 22.5 CSS px action-top difference. The corrected capture measured zero
for both. The intentional control retained a 6 px inset. The current
`spacing/scripts/guides.js` independently proposes neighboring-grid edges,
equal-height card action **bottoms**, and repeated wrapped side-label form
controls. Its findings are hypotheses. Action-bottom spread and the historical
action-top measurement are distinct metrics.

- **Gridlines** adds the most to repeated toolbar, sidebar, menu, and table
  rows. Its probe uses DOM ranges for text, boxes for controls, and SVG bounds
  where available. DOM range geometry does not prove exact glyph ink or focus
  order. On Northstar, use its idea of named anchors and visible evidence with
  UIKit's existing cross-grid and action heuristics.
- **UI UX Audit** offers a useful enclosing-box filter. Its 2–6 px band alone
  cannot distinguish the measured accidental grid shift from the approved
  6 px inset. Its global score and hard-coded thresholds would add a new
  judgment policy without resolving that ambiguity.
- **Renderlint** illustrates measuring a reached state such as an open menu
  rather than only a default page. Its collision rules are relevant to
  UIKit layout and overlap work. They do not select a shared design guide.

These are source-level walkthroughs. The upstream scripts were inspected and
were neither installed nor executed.

## Adapt the useful mechanisms

| Decision | Destination | Acceptance case |
| --- | --- | --- |
| First, add repeated-row anchor roles | Extend the spacing guide with equivalent-row groups and separate label start, icon center, and control box edge. Prefer declared guides. Compare inferred groups only inside the same semantic region and preserve CSS pixel precision. Start with a toolbar or sidebar fixture before automating additional layouts. | Supply a region and viewport, no selectors for the shifted item. A 3 px label shift in an otherwise aligned group is reported with its target and signed delta. Two different icon box sizes with the same visual center remain valid. Ambiguous peers produce a candidate requiring confirmation. |
| Second, improve evidence and exceptions | Reuse the existing guide script and screenshot capture. Put role, reference, and delta on or beside the selected guide. Keep explicit design exceptions and report the viewport, state and method used. | A blind evaluation detects both Northstar defects and links their measured guides. The corrected screen and the allowed 6 px inset produce no defect. Do not give away the relationships in the prompt. |
| Then vary actual states and widths | Extend the fixture harness with a populated state, a reachable menu or popover, and the intended narrow breakpoint. Report a change from shared-track layout to deliberate stacking separately. | A state-dependent misalignment is found only in the affected state. At the narrow breakpoint, valid stacking passes and an unvisited state appears as untested. |

Keep current grid, action, and form-control coverage. Do not introduce a new
`alignment` skill, a separate browser runtime, a global alignment score, or
a shared pixel rule for every component. Consider shared CSS tracks, flex,
or subgrid when the project's intended relationship calls for them.

Use locally authored guidance and geometry helpers. Borrow mechanisms with
pinned provenance. If a later change copies source material, verify its
license and retain required notices.

## Executed checks

A fresh read-only Codex CLI session explicitly read all three source skill
files in sequence and used a supplied local corpus of the three public
candidates. Its trace showed the skill reads and source inspection. It ranked
the same three candidates in the same order, identified current UIKit guide
coverage, and proposed separate content and box anchors, uneven-copy card
checks, and reuse of reachable states. This run exercised the source-level
handoff and kept its response at the proposal stage. Discovery in the wider
public ecosystem was done separately in the parent review. The Codex run used
explicit reads with an earlier wording of the comparison description. It
does not establish native skill selection, comparative uplift, Claude
behavior, or the effectiveness of the proposed UIKit changes.

A fresh Chrome run of the existing UIKit `stress-lab/form-alignment.cjs` fixture
detected a −23.109375 CSS px control-start difference at 900 px in the
before state. At 900 px after the change and at 375 px after stacking, the
difference was zero and no form guide warning was emitted. Existing assertions
also passed for label focus, save behavior and mobile overflow. This is
verification of the current UIKit baseline on the existing synthetic fixture.
