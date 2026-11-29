# Skillkit first beta candidate

Candidate: Python distribution `biwsantang-skillkit` 0.7.0b1 and plugin
`skillkit` 0.6.16. They are independently versioned. Nothing has been published
or tagged as part of this preparation.

## Product boundary

The CLI checks marketplace structure and links, offers advisory prose checks,
and inventories filesystem skills. It also includes a behavioral evaluation
runner for trusted cases in disposable fixtures; fixtures do not provide a
security boundary. The plugin supplies authoring and review guidance. The check
action runs marketplace validation; it does not establish behavioral or
security review. See the README and rule guide for commands and limitations.

## Evidence gathered locally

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
  A hosted workflow dispatch, PyPI
  Trusted Publisher configuration, and upload have not been tested.

## Before deciding to publish

1. Review the candidate snapshot and choose the exact release commit. The
   `biwsantang/skillkit` repository was created private on 2026-11-29; keeping
   it private does not constitute a public release.
2. Run the full checks on that exact commit and review the results, package
   contents, license, project URLs, and version. Test the published-facing
   plugin and check action from a separate repository on a hosted runner.
3. Repeat the fresh Claude consumer test after the session limit resets and
   report the observed behavior. Do not promise deterministic agent judgment.
4. Configure the `pypi` environment and pending Trusted Publisher for the exact
   repository and workflow. Create the matching version tag only after review,
   and run the manually dispatched workflow with `publish` left false. Inspect
   the artifacts and hosted results.
5. Treat enabling `publish` as a separate release decision. After publication,
   verify the real PyPI install and update the README's unpublished status. Do
   not claim PyPI or hosted action verification before it actually happens.
