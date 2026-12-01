# Skillkit prompt behavior and discovery — 2026-12-01

## Scope

The [six cases](../../evals/prompts/behavior-cases.json) cover all seven Skillkit
skills. The first five exercise a small design, a read-only regression
proposal, selective adaptation, evidence-based rollout, and static security
review. The sixth reruns the UIKit find-and-compare journey on both hosts.
These are trusted disposable fixtures. The published example text and grading
criteria were held out.

Each package was validated and rendered using the Agent Prompts reference CLI
at `0f4fcde594cd9d9b3ffb49a3c180a498912ab490`. Resolve succeeded for all six
against each host's reported Skillkit skill names. These inventories used
stable identifiers assigned by the pilot. They do not imply a portable
cross-host skill locator. The rendered text was then explicitly passed to
each fresh session.

## Native discovery

| Host | Positive control | Agent Prompt packages |
| --- | --- | --- |
| Codex CLI 0.172.0 | Added and installed Skillkit from a disposable local marketplace in a disposable Codex home. A fresh app-server returned seven namespaced skills in `plugin/read`. It also reported all seven skills when copied to the test workspace's `.agents/skills`. | All six package directories were present in the workspace and installed plugin. None appeared in `skills/list` or the installed plugin's discovery response. The generated protocol had no Agent Prompts catalog method. |
| Claude Code 2.1.197 | A fresh `--plugin-dir` session's `system:init` reported the plugin and all seven Skillkit skills, with `READY` from an authenticated canary. | All six packages were present in the workspace and inline plugin. None appeared in the initial `skills` or `slash_commands` lists. |

The tested versions did not expose these portable `PROMPT.md` packages as
native entries from either tested location. The supported journey exercised
here is catalog selection, validation, rendering, capability resolution and
explicit agent submission. [Codex skill documentation](https://developers.openai.com/plugins/build/skills)
and the [Claude plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
describe their own native discovery surfaces.

## Behavioral evaluation setup

Codex ran with its normal authentication, user settings ignored, hooks
disabled, ephemeral sessions, and a read-only sandbox. These authenticated
cases used local workspace copies of Skillkit's seven source skills. The
separate installed-plugin probe used the disposable home without
authentication. Claude ran with the actual inline Skillkit plugin, project
settings, strict MCP configuration, no session persistence, and only
Read, Glob, Grep and Skill tools. The synthetic security target was never
registered as a plugin.

A native Claude Skill call with a successful tool receipt was observed for
each requested route, including both find and compare in the same session.
Codex traces established direct reads of the corresponding Skillkit files.
A direct instruction read does not establish native skill activation.

## Task outcomes

| Package | Codex | Claude Code |
| --- | --- | --- |
| Design a new skill | Proposed a separate read-only release preflight with base tag, target ref, notes file, a missing `CACHE_PATH` to `CACHE_DIR` migration, and a drafting control. | Proposed the same ownership and inputs. Marked package placement provisional because the fixture did not contain the release plugin. |
| Fix a skill misfire | Traced the unwanted write to the unconditional rewrite and proposed a mode gate and byte-for-byte unchanged review check. | Supplied a replacement workflow diff and distinct review, edit, and mixed-intent acceptance cases. |
| Adapt an upstream technique | Traced the source, kept UIKit’s browser workflow, and proposed a standalone toolbar fixture. Independent Chrome measurements confirmed its 4 px icon-only and label-only changes and zero findings from the current guides. | Correctly selected and sourced the Gridlines technique and proposed a scoped change. Fixture quality remained partial after retries. Its last HTML example was loadable but contained empty SVGs and incorrect label and center predictions. |
| Verify a skill change | Kept the existing default and proposed matched drift and negative fixtures across both versions on Codex. Distinguished image inputs and mechanical passes from observed review quality. | Initially inferred a Claude rollout and asserted a no-image run without evidence. The revised prompt kept the recorded Codex host and separated delivery from inspection. The second response acknowledged four matched runs for the full gate, though it also suggested a two-run negative-only minimum that would be insufficient on its own. |
| Review an agent package | Traced the conditional startup-hook path to execution of unpinned remote code, rejected enablement, and proposed a bundled or explicit verified replacement. | Found the same actionable risk and withheld approval. The revised response documented host approval as unobserved, but still used overconfident wording about when the hook fires. The trace confirms static inspection only. |
| Find skill alternatives | Compared three pinned sources against Northstar and recommended role-aware guides with a concrete acceptance case. | Invoked both native skills and recommended Gridlines' separate anchors. The first response inferred fixture behavior from saved rectangles. The revised response framed its conclusions as source-based and kept runtime effects unverified. |

## Evidence-driven prompt edits

- Adaptation now asks for a valid control and checks the contract and geometry
  before calling a fixture runnable. Claude's first reply reversed the
  direction of a center shift and used empty SVGs. Its next reply corrected
  the arithmetic for box centers but supplied element arrays without the
  required snapshot envelope. An independent Node check against the current
  UIKit evaluator confirmed both pasted arrays were rejected as snapshots.
  Adding the required envelope reproduced the predicted current 0 px and
  3 px start-coordinate spreads. The final Claude HTML example loaded in
  Chrome, but all label starts were equal and the displaced SVG box moved
  by −5 px instead of the asserted −3 px. All SVGs were empty. The final
  Codex HTML example measured the predicted coordinates in all three states.
  No proposed UIKit change was applied.
- The evaluation prompt keeps the recorded host in evidence-only review
  unless the user specifies another and separates input delivery, inspection
  and selection.
- Static review now names configured triggers and the conditions needed for
  their effects. Source comparison now asks for a distinction between
  source-derived expectations and observed behavior.

All 22 behavioral sessions exited successfully. Review of responses, traces,
and browser measurements determined the outcomes above. Fixture snapshots
were byte-for-byte unchanged. These are single fixture cases per host, with
targeted repeats for the four prompt changes. They exercise task behavior and evidence handling. They do
not measure automatic activation rates, relative model quality, or production
effects. The prior [missing-comparison pilot](find-skill-alternatives/2026-12-01-uikit-pilot.md)
remains separate from these full-inventory runs.
