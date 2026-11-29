# Running Skillkit tools

Use the repository's configured, reviewed Skillkit version. From a local checkout, `uvx --from /path/to/skillkit skillkit check --target <skill-path> --scope target` runs without a permanent installation. Once `biwsantang-skillkit` is published, use a reviewed pinned release with `uvx biwsantang-skillkit@<version> check --target <skill-path> --scope target`.

The plugin can still provide qualitative guidance when the CLI is unavailable. Report any automated check that was not executed as not verified. Behavioral execution requires an authenticated agent and may incur model charges. `skillkit eval` uses disposable fixtures for trusted cases; it does not prove isolation. Establish appropriate containment separately for untrusted or high-risk cases. The evaluator copies and hashes transitive Markdown-linked plugin files. Unlinked runtime dependencies are not automatically discovered.
