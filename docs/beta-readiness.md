# Skillkit first beta candidate

On 2026-11-29, version 0.7.0b3 was published to PyPI and GitHub as a
prerelease. A clean PyPI install and a GitHub-hosted check action in a separate
consumer repository passed. The consumer verification repository was archived.
A Codex plugin installation from the public tag also passed. The initial 0.7.0b1
rehearsal and its remaining limitations are recorded below.

Initial rehearsal: Python distribution `biwsantang-skillkit` 0.7.0b1 and plugin
`skillkit` 0.6.16. They are independently versioned. Private tag `v0.7.0b1`
points to `3257d697ef36568dfeb5842d2c186df935d1707a`. Nothing has been
published to PyPI or released publicly at the time of that rehearsal.

## Product boundary

The CLI checks marketplace structure and links, offers advisory prose checks,
and inventories filesystem skills. It also includes a behavioral evaluation
runner for trusted cases in disposable fixtures; fixtures do not provide a
security boundary. The plugin supplies authoring and review guidance. The check
action runs marketplace validation; it does not establish behavioral or
security review. See the README and rule guide for commands and limitations.

## Evidence gathered

- Built a wheel and source distribution and ran strict Twine metadata checks.
- Installed the wheel in a new environment and ran `skillkit check` and
  `inventory` against a separate temporary Git repository with a sample plugin.
  Also ran `uvx` from the source checkout in that consumer repository.
- Ran the composite check action's actual shell in the consumer, with pip pointed
  at a locally built beta wheel. A valid sample passed and a name/directory
  mismatch failed. This is a local shell test, not a GitHub-hosted action run.
- Codex loaded the installed improvement skill in a fresh consumer session and
  reviewed the sample. Claude reported the plugin installed and enabled, but
  its fresh consumer run was blocked by a session limit. A previous naming
  evaluation recorded inconsistent Claude behavior; see
  `authoring/results/skillkit/create-skill/2026-11-29-naming-guidance.md`.
- The full local `just verify` suite passed. The workflow passed static checks;
  its matching and mismatching tag gate and safe manual default were tested.
  Hosted CI passed at the tagged commit on Python 3.10, 3.12 and 3.14, and
  the manually dispatched release workflow built artifacts with `publish=false`
  and skipped the publish job. PyPI Trusted Publisher and upload remain untested.

## Before deciding to publish

1. Review the candidate snapshot at the private tag, including commit history
   and author metadata. The
   `biwsantang/skillkit` repository was created private on 2026-11-29; keeping
   it private does not constitute a public release.
2. Run the full checks on that exact commit and review the results, package
   contents, license, project URLs, and version. Test the published-facing
   plugin and check action from a separate repository on a hosted runner.
3. Repeat the fresh Claude consumer test after the session limit resets and
   report the observed behavior. Do not promise deterministic agent judgment.
4. Configure the `pypi` environment and pending Trusted Publisher for the exact
   repository and workflow. Inspect the hosted dry-run artifacts and results. If
   the candidate code changes, create and test a new version and tag; do not
   silently repoint the existing tag.
5. Treat enabling `publish` as a separate release decision. After publication,
   verify the real PyPI install and update the README's unpublished status. Do
   not claim PyPI or hosted action verification before it actually happens.
