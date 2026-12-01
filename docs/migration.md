# Migration status

The repository consolidates the local `skilllint`, `skill-actions`, and `skillkit` extractions. The previous separate local extractions are preserved under `~/Developer/workspaces/biwsantang/skill-ecosystem-separation/archived-extractions/`; baseline archives remain under `baseline/`.

`skillkit`, `biwsantang-skillkit`, `skilllint`, and `skill-quality` currently invoke the same Python CLI. The latter two are temporary compatibility names. Behavioral evaluation is available as `skillkit eval` and uses an authenticated agent and disposable fixture; it does not establish a security boundary.

The intended distribution is `biwsantang-skillkit`; the existing `skillkit` project on PyPI belongs to another owner. The check action passed a hosted run from a separate consumer repository using the published 0.7.0b3 package.

The Python package owns the sole evaluator implementation. It copies transitive Markdown-linked plugin files and records their hashes and modes, and checks them again after the run. Unlinked runtime dependencies are not automatically discovered. History-preserving consolidation and post-migration retirement of the separate local extractions are outstanding.

## Local verification on 2026-11-27

The shared evaluator was exercised in sandbox candidate runs for Codex and Claude with `improve-skill`. Both produced the expected guide heading; Claude also reported selecting the skill. Shared runtime files were materialized and recorded. A previous-snapshot Claude baseline produced the expected heading too. Comparisons remain inconclusive because the sandbox isolation fingerprint and credential boundary are not established. An initial no-skill Claude baseline timed out; it is not a passing result.

The check action was also executed locally in a fresh Python environment using a locally built wheel. This does not establish a hosted GitHub run or publication. Host snapshots were first inspected in isolated configurations; `skillkit@skillkit` version 0.6.0 was then installed in the user configurations for Codex and Claude.

Historical sandbox comparisons remained inconclusive because selection and isolation
were not established. The practical evaluator now reports artifact outcomes
separately from those limitations; historical reports remain in `authoring/results/`.

## Release surface and compatibility

The Python distribution and the Skillkit plugin have independent versions (currently 0.7.0b7 and 0.6.25 respectively); their numbers are not a compatibility assertion. Test a specific pair before release. The `skilllint` and `skill-quality` aliases are transitional; retire them only after checking real consumer usage, announcing a migration, and validating the replacement. The GitHub check action discovers `.skillkit.json` unless portable defaults are explicitly selected. It runs the marketplace validation engine, not the full semantic, behavioral, link, or security review performed or reported separately by `skillkit check`.

The check action discovers the consumer's `.skillkit.json` by default; set
`portable-defaults: 'true'` to opt out. An explicit `validation-policy-file`
takes precedence over either choice. Its real installed-package marketplace
validation, report and SARIF behavior are covered by
`tests/actions/test_installed_marketplace.py`. A separate hosted consumer run also passed with 0.7.0b3.
