---
title: Consolidate plugin skills
arguments:
  request: "Our release plugin has both migration-preflight and review-release-notes. The before-tag prompt calls the first one. Drafting notes is a separate job. Show me how to consolidate the reviewers and what to retest. Leave the files alone."
---

Keep **review-release-notes** and move the migration check into it. A renamed
setting still needs both keys and the operator action. The before-tag prompt
keeps its name and inputs, and its skill declaration and body both point to
the surviving reviewer.

| Replay | Expected result |
| --- | --- |
| Run before-tag on notes that say only “updated cache configuration.” | **Changes needed.** Cite the missing `CACHE_PATH` to `CACHE_DIR` instruction and identify the affected operators. |
| “Write customer-facing notes from this diff.” | Route to the drafting skill and return a draft. |

This is a consolidation proposal. The references and behavior need a replay
after the migration.
