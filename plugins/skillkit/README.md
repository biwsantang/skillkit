# Skillkit plugin

Seven Codex and Claude Code skills support finding (`find-skills`), comparing (`compare-skills`), creating (`create-skill`), improving (`improve-skill`), adapting (`adapt-skill`), evaluating (`evaluate-skill`), and reviewing the security of (`review-security`) agent skills. They are distributed together as an agent plugin; the shared Python CLI and GitHub actions are separate distribution surfaces in this repository.

A core workflow designs plugins from user journeys and capability ownership, then verifies individual skills and end-to-end composition separately. Cross-plugin journeys are evaluated when relevant; authored cases are not reported as executed results.

The complete plugin is the supported installation unit: its skills share plugin resources and are not promised to work when copied individually. Optional peer routes should fail gracefully when unavailable.

The instructional workflows remain usable without the CLI. Use `skillkit check` for automated validation when available, and state explicitly when a requested check was not run. See [tooling guidance](references/tooling.md) for local and future version-pinned execution.

Behavioral evaluation uses an authenticated agent and disposable fixtures, and real model runs may cost money. Establish separate isolation for untrusted or high-risk cases. The CLI runner copies and hashes transitive Markdown-linked plugin files; unlinked runtime dependencies are not automatically discovered.

The repository and package have not yet been published. Claude and Codex marketplace installation has been checked with local isolated configurations; individual skill activation has not been established by those checks.
