# Skillkit

A Python toolkit and agent plugin for creating, validating, evaluating, and maintaining agent skills and marketplaces for Codex and Claude Code. This repository is in development; the distribution and GitHub actions are not published yet.

## Try the beta candidate

The beta candidate is **not published yet**. From a reviewed local checkout,
install [uv](https://docs.astral.sh/uv/) and run this in the repository you want
to inspect (replace the path with your Skillkit checkout):

```sh
uvx --from /path/to/skillkit skillkit check
uvx --from /path/to/skillkit skillkit inventory
```

`check` reports structural checks, links, and advisory prose findings separately.
It does not claim that an agent ran the skill, that behavior was evaluated, or
that a security review was performed. `inventory` reports files, not installed
skills. Use `skillkit check --help` for output formats and host-specific options.

For repeated use, run `uv tool install /path/to/skillkit` and then `skillkit
check` in the target repository. After publication, the intended zero-install
command is `uvx --from biwsantang-skillkit==0.7.0b1 skillkit check`; it will not
work from PyPI until this candidate is actually published. To use a reviewed
public Git commit instead, use `uvx --from
'git+https://github.com/biwsantang/skillkit@COMMIT' skillkit check` after that
commit is available remotely. The old `skilllint` and `skill-quality` commands
are transitional aliases.

## Install the agent plugin

For a local marketplace checkout, configure and install the plugin with the
host you use. Replace the path with the absolute path to the Skillkit checkout:

```sh
# Codex
codex plugin marketplace add /path/to/skillkit
codex plugin add skillkit@skillkit

# Claude Code
claude plugin marketplace add /path/to/skillkit
claude plugin install skillkit@skillkit
```

Start a new session after installation. The plugin and CLI are distributed
separately: installing the plugin does not install the Python CLI. The plugin's
skills can guide work without the CLI, but automated checks must be reported as
unverified if they are not run. After a public repository release, a reviewed
repository URL or commit can replace the local marketplace path.

## Products

- `src/skillkit/`: shared Python validation, policy, reporting, and evaluation runner. `skillkit check`, `lint`, `inventory`, and `explain` run static operations; `skillkit eval` runs trusted behavioral cases in disposable fixtures using an authenticated agent; a fixture alone is not a security boundary.
- `plugins/skillkit/`: five agent-facing skills for creation, improvement, adaptation, behavioral evaluation, and security review. A plugin can be used without installing the CLI; report automated checks as unverified when they were not run.
- `actions/check/` and `actions/release/`: GitHub automation. The check action installs a specified `biwsantang-skillkit` release; it cannot install an unpublished version from PyPI.

For source-quality rule defaults, configuration, and limits, see [the rule guide](docs/rules.md).

## Configuration

`.skillkit.json` combines optional scaffold identity, lint, and prose settings:

```json
{
  "developer-name": "Example",
  "lint": {
    "extends": "default",
    "allow-plugin-references": true
  },
  "prose": { "styles": ["Skill"] }
}
```

Optional accepted-findings baselines are stored separately in `.skillkit-baseline.json`.
The configuration is the only automatically discovered project settings file;
`lint` and `prose` are separate sections with independent validation. Built-in
presets, schemas, and prose styles are packaged under `src/skillkit/data/`.

Plugin-wide composition belongs in `authoring/specs/<plugin>/composition.json`,
skill output declarations belong in `authoring/specs/<plugin>/<skill>.output.json`,
and evaluation cases belong beside the plugin or skill they evaluate. Host
manifests, marketplaces, and hooks stay in their host-defined locations. The
`manifest-identity-drift` and `catalog-identity-drift` warnings highlight shared
identity differences without replacing host-specific metadata.

## Verification and benchmarks

Install uv, Node 22, and just, then run `just setup` and `just verify`.
Use `just hooks-install` to enable optional local checks. For pinned bootstrap
commands, individual checks, release preparation, and coverage, see
[contributing and releases](docs/contributing.md), the
[beta readiness report](docs/beta-readiness.md), and the
[Python engineering conventions](docs/conventions.md).

The benchmark generates temporary 100, 1,000, or 10,000 skill fixtures (`--skills`) and measures an offline end-to-end check. Its numbers are observations on the measured machine, not guarantees. Network checks, model calls, and release operations are separate.

The shared evaluator materializes transitive Markdown-linked plugin files and records their hashes and modes, and checks them again after the run; it does not discover unlinked runtime dependencies. See [migration status](docs/migration.md).
