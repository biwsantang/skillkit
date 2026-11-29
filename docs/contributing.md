# Contributing and releases

Skillkit supports Python 3.10 and later and contains Node-based GitHub Actions.
Install uv, Node 22, and just 1.55.1 (or invoke `uvx --from
rust-just==1.55.1 just`). From the checkout, run `just setup`, then `just
hooks-install` to opt in to Lefthook 2.1.15. Hooks check staged Python files
without rewriting them, check staged whitespace, and validate staged JSON, TOML,
and YAML syntax. Ruff reads the working-tree contents of staged paths, so stage
your intended changes before committing. Fixtures are excluded from
Python formatting because their bytes can be test data. Hooks are convenience
feedback; CI runs independently.

Use `just quality`, `just python-tests`, `just node-tests`, and `just package`
for individual checks, or `just verify` for the full local suite. `just
coverage` reports branch coverage without imposing an arbitrary threshold.
`just audit` checks locked Python runtime and both Node release dependency sets
for known vulnerabilities and
needs network access; investigate findings and update affected dependencies.
`just dependencies` checks package imports, with the documented dynamic
pymarkdown import excluded. `just workflow-checks` validates and audits the
repository's GitHub workflows. Versions are selected by `uv.lock` and pinned
bootstrap commands. CI uses the same recipes and tests Python 3.10, 3.12 and
3.14. The audited requirements include the full locked runtime dependency
set; advisories are time-dependent.

`just package` builds a wheel and source distribution, checks the wheel for
runtime data and accidental authoring/test directories, installs both into
separate temporary environments, and runs the CLI outside the checkout. It does
not publish anything. The plugin bundle and Python distribution have separate
versions and release boundaries.

For the Python candidate, inspect the full changes, version and artifacts, and
run `just verify` plus a consumer-repository test. The manually dispatched
[PyPI workflow](../.github/workflows/publish-pypi.yml) defaults to build and
validation only. It requires the selected ref to be the version tag
`v<project.version>`, runs Python quality checks and tests, builds wheel and source
distributions, checks package
metadata, and uploads the artifacts to that workflow run. The publishing job
runs only when `publish` is explicitly selected, and uses the `pypi`
environment and PyPI Trusted Publishing. The environment must be configured
separately; creating it does not add protection rules. Before a real release,
configure the pending publisher on PyPI for this repository, workflow filename, and environment;
review the tag, workflow and environment protections. A dry run does not verify
PyPI credentials or publish anything. Do not select `publish` without the release
decision. Hosted execution is not established by local validation.

Dependabot proposes updates for the Python lock, Node release tooling and
GitHub Actions. Review each update and its tests; an automatic update is not a
security approval. Secret scanning can be run separately with Gitleaks; review
findings and avoid exposing matching content in logs. No automatic history
rewrites or publication are performed by these commands.
