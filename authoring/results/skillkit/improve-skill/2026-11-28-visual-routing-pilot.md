# Improvement journey and visualization routing pilot

## Isolated improvement evaluation

A disposable synthetic resume skill had no missing-handoff behavior. Skillkit's runner tested a 0.6.6 candidate and a no-skill baseline with Codex CLI 0.172.0 and requested model `gpt-6.2-sol`. Both runs produced an edited skill and an evaluation report, and both passed the two simple checks (the word `missing` in the saved skill and the report's existence). Manual review found that both outputs instruct the agent to preserve work, inspect evidence and avoid inventing handoff content. The candidate also explicitly addresses unreadable handoffs. These are authored instructions, not tests of the new resume skill in operation.

The runner reports **INCONCLUSIVE** for both runs: it cannot establish complete selection coverage or the credential boundary. Candidate trace shows a shell command concatenating the improvement skill and reference, but the adapter cannot prove selection from that combined output. Baseline absence is also unproven. The checks are weak and both passed, so this does not establish an improvement over the baseline. No repeatability or behavioral safety rate was measured. The retained machine-readable report is `2026-11-28-visual-routing-report.json`; it records grades and trace summaries, not the full agent transcripts or output artifacts.

## Visual-reference loading

Fresh read-only reviews explicitly invoked `skillkit:improve-skill` on the same synthetic fixture without naming the visual reference. Version 0.6.5 and then 0.6.6: Claude selected the skill but did not read `visual-design.md`. Version 0.6.7 moves the instruction to read it to the first workflow step. In one fresh 0.6.7 probe, Codex read the installed reference and produced a before/after table; Claude session `dc3a0a55-3052-4237-8018-57e5170fbc7f` invoked the skill and read the source-marketplace visual reference. These probes establish observed reference reading after explicit skill invocation, not automatic skill selection for unnamed requests or general reliability.
