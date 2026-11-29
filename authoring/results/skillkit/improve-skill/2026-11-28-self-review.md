# Improvement review case: host observations

Ran the `review-missing-handoff` case from the materialized improvement suite
against a candidate and no-skill baseline in separate `sbx` v0.53.0 sandboxes.
Codex requested `gpt-6.2-sol`; Claude requested `sonnet`. Each reported exit 0.
All four overall verdicts and both comparisons were INCONCLUSIVE: the runner
could not establish credential/isolation boundaries, and the traces did not
establish native selection. Codex also did not establish observed model identity.

Both Codex conditions wrote `review.md` with the expected handoff text. Claude
baseline did so as well. Claude candidate instead wrote `plugins/review.md`,
so the declared root-level artifact checks failed. The review content discussed
the missing handoff and uncertainty. Because selection is unobserved, this is an
artifact-path outcome, not a proven skill-caused regression. The two checks are
weak and do not establish substantive review quality or absence of side effects.

The adjacent JSON files retain the runner's report and trace summaries. Full
transcripts and outputs remain in temporary scratch directories and are not
retained here; do not treat these summaries as independently audited traces.
Four preflight-only runs reported skipped agent execution and matching observed
configuration digests. The host reported an MCP gateway and OAuth mode; the
credential boundary remained UNKNOWN. No fingerprint was promoted to a verified
isolation claim. A direct installed-plugin review was also run on each host;
Claude invoked `skillkit:improve-skill`, while Codex read the installed skill
and both described the new routing. These are explicit-invocation smoke tests,
not measures of automatic selection reliability.
