# Skillkit

A Python toolkit and agent plugin for creating, validating, evaluating, and maintaining agent skills and marketplaces for Codex and Claude Code. Skillkit is in beta.

## Try Skillkit

Install [uv](https://docs.astral.sh/uv/) and run these commands in the repository
you want to inspect:

```sh
uvx --from biwsantang-skillkit==0.7.0b7 skillkit check
uvx --from biwsantang-skillkit==0.7.0b7 skillkit inventory
```

`check` reports structural checks, links, and advisory prose findings separately.
It does not claim that an agent ran the skill, that behavior was evaluated, or
that a security review was performed. `inventory` reports files, not installed
skills. Use `skillkit check --help` for output formats and host-specific options.

For repeated use, run `uv tool install biwsantang-skillkit==0.7.0b7` and then
`skillkit check` in the target repository. To use a local checkout instead, run
`uvx --from /path/to/skillkit skillkit check`. The old `skilllint` and
`skill-quality` commands are transitional aliases.

## Install the agent plugin

Configure the marketplace and install the plugin with the host you use:

```sh
# Codex
codex plugin marketplace add biwsantang/skillkit
codex plugin add skillkit@skillkit

# Claude Code
claude plugin marketplace add biwsantang/skillkit
claude plugin install skillkit@skillkit
```

A local marketplace checkout can also be used as the source. Start a new session
after installation. The plugin and CLI are distributed separately: installing
the plugin does not install the Python CLI. The plugin's skills can guide work
without the CLI, but automated checks must be reported as unverified if they
are not run.

## Products

The [Skillkit prompt catalog](prompts/README.md) contains six reusable Agent
Prompt packages covering the seven plugin skills. Use a trusted, separately
obtained reference CLI to validate and render a package. For example:

```sh
skillkit prompt validate ./prompts/find-skill-alternatives --validator /path/to/agent-prompts-spec/scripts/agent-prompts.mjs
skillkit prompt render ./prompts/find-skill-alternatives --args values.json --validator /path/to/agent-prompts-spec/scripts/agent-prompts.mjs
```

Pin the reference checkout and install its Node dependencies separately. The
`AGENT_PROMPTS_CLI` environment variable can supply the CLI path. This adapter
passes through validation, read, render, resolve and examples operations; it
does not establish native discovery, capability availability, behavior, or
security. The Agent Prompts format is a draft and may change.

- `src/skillkit/`: shared Python validation, policy, reporting, and evaluation runner. `skillkit check`, `lint`, `inventory`, and `explain` run static operations; `skillkit eval` runs trusted behavioral cases in disposable fixtures using an authenticated agent; a fixture alone is not a security boundary.
- `plugins/skillkit/`: seven agent-facing skills for discovery, comparison, creation, improvement, adaptation, behavioral evaluation, and security review. A plugin can be used without installing the CLI; report automated checks as unverified when they were not run.
- `actions/check/` and `actions/release/`: GitHub automation. The check action installs a specified `biwsantang-skillkit` release from PyPI.

To run the check action after checking out your repository in GitHub Actions:

```yaml
- uses: biwsantang/skillkit/actions/check@v0.7.0b7
  with:
    version: 0.7.0b7
    comment: 'false'
```

For agent-guided authoring, use the plugin's `create-skill` or `improve-skill`
route. The creator's repository scaffold supports type-aware starters and a
preview; generated placeholders require authoring. The CLI exposes the same
utilities: `skillkit author scaffold --help`, `skillkit author coverage --help`,
`skillkit author review --help`, and `skillkit author compare --help`.
For behavior review, use `skillkit eval` for trusted cases and the review renderer
to inspect artifacts and traces. A passing structural or mechanical check does
not establish discovery, artifact quality, security, or comparative improvement.
The plugin and CLI are versioned separately; test the specific pair in use.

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
