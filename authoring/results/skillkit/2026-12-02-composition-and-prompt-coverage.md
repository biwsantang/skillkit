# Skillkit ownership, composition, and prompt coverage

Tested the local candidate on `feat/discover-skill-ideas`. Build and policy
checks used the source checkout. Agent work ran in disposable fixtures. The
candidate was neither published nor installed over either host's active plugin.

## Composition rerun

Codex CLI 0.172.0 and Claude Code 2.1.197 each reviewed the 11 changed or new
cases in [the composition suite](../../evals/skillkit/composition.json).
Both assigned new capabilities to creation and existing changes to improvement.
Both routed mixed retirement through improvement, identified the creation
subtask, distinguished bundled and standalone references, and applied the
two-revision limit with an earlier stop when the failure needs another remedy.
Both distinguished conditional security or independent evaluation from
lightweight author verification.

Those were read-only routing decisions against the candidate guidance. The
host did not execute the composition file. The other 26 authored cases and
an actual repeated fix-and-evaluate loop were outside this rerun.

Each host separately completed the mixed migration in the release-lab
fixture. Byte comparison showed four intended changes in each copy: an
artifact verifier was added, the notes reviewer absorbed the migration rule,
the duplicate preflight was removed, and its existing prompt caller was
retargeted. The original inputs, other skill, and fixture manifests stayed
unchanged.

| Fresh request | Evidence in both hosts |
| --- | --- |
| Render and replay the existing before-tag package | Used the surviving reviewer and found that the notes omitted `CACHE_PATH`, `CACHE_DIR`, and who must act. |
| Draft release notes | Used the drafting skill and returned customer-facing notes without applying the preflight verdict. |
| Check the artifact digest | Used the new verifier and reported the expected/observed mismatch. |

Claude receipts confirmed successful native invocations of the three
release-lab skills. Codex traces confirmed direct reads of the selected
skill files. Prompt text was rendered and submitted explicitly.

## Coverage gate

All nine [Agent Prompt packages](../../../prompts/README.md) validated and
their references resolved against the seven checked-in skills. Six skills
have two callers, and evaluation has three. The source policy enables
`lint.require-prompt-coverage`. On a separate fixture with this same policy,
the CLI passed the intact catalog, failed when security review had one
caller, and failed for all seven skills when the catalog was absent.
The gate measures declared references. Behavioral contribution and native
routing require separate evidence.

Both hosts also answered the three new rendered prompts in a read-only
fixture. Consolidation preserved the caller and supplied replay cases.
Release preparation left the publication decision pending actual package
inspection. In the upstream trial, one response initially conflated a clean
fixture with a no-skill run and later treated a reported miss as confirmed.
The prompt now calls for matched defect and clean fixtures and labels
uninspected gaps as hypotheses. Fresh reruns in both hosts kept the missing
sources and unexecuted trial open.

Ruff lint and format, mypy, source-distribution and wheel installation,
marketplace structure and links, and the Python suites passed. One existing
prose advisory and one skipped test remain.
