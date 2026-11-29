# Hook inspection and fixtures

`skillkit hook lint --runtime codex` and `--runtime claude` inspect plugin hook sources and common handler shape under `plugins/`, plus skill frontmatter in plugins and project `.claude/skills` and `.agents/skills`. Codex manifest declarations replace its default file; the Claude profile also considers its default hook file. Invalid JSON or skill hook YAML, missing declared files, escaping paths and malformed common structure are errors. Skill hook YAML aliases are rejected by this inspector. Codex skill-frontmatter registration is not established, and prompt and agent handlers are flagged because documented Codex behavior skips them. Unknown events and other non-command handlers are unverified. The event lists are documentation snapshots, not exhaustive host-version schemas; registration, installation and trust remain `NOT_VERIFIED`.

Claude supports hooks in skill frontmatter once the skill is invoked; these persist for the session unless configured otherwise. A skill with Claude-specific `hooks` is not a portable Agent Skills document. The default `skillkit check` remains strict; opt in to the Claude extension and hook inspection with `skillkit check --runtime claude --runtime-version 2.1.197`. The normal check still applies the portable metadata rules to other fields and reports hook findings under specification. `--runtime codex` checks Codex compatibility while retaining the portable skill frontmatter rules. Do not treat an inspection pass as proof of activation.

`--runtime-version MAJOR.MINOR.PATCH` is also accepted by `skillkit hook lint`. Known Claude minimums are checked for `PreSkillShellCommand` (2.1.332), `onFailure` on command or HTTP handlers (2.1.295), and `onFailure` on MCP handlers (2.1.328). A feature used before its documented minimum is an error; if a needed version is absent, the result is unverified. Version coverage is explicitly partial, including for Codex, where these checks do not establish minimum versions. Unknown events and host-specific extensions remain unverified rather than being presumed compatible. These bounds follow the [Claude Code hooks reference](https://code.claude.com/docs/en/hooks); host versions and documentation can change.

The existing `validate-python-hooks` policy continues to enforce the repository's narrower Python convention, including helper syntax and references; it is not the universal hook specification. The new common inspector does not require that convention.

Fixture testing explicitly executes a **trusted local command**, with JSON input and bounded wall time, in a temporary working directory and a minimal environment. It is not a sandbox: commands can access the filesystem and network permitted to the invoking user. Never run untrusted hooks with this command. Fixture execution does not test matching, host registration, host timeout semantics, or agent behavior.

```json
{"input":{"hook_event_name":"SessionStart"},"expect":{"exit_code":0,"stdout_json":{"ok":true}}}
```

```sh
skillkit hook test --fixture fixture.json --timeout 5 -- /usr/bin/python3 /absolute/path/to/trusted-hook.py
```

Assertions may use `exit_code`, `timeout`, `stdout_contains`, and exact `stdout_json`; at least one is required. The runner kills the process group on timeout and marks truncated output as failure. Exit code 0 means the declared assertions passed, not that a host would interpret the handler's output as intended. Verify runtime registration, trust and event-specific output separately using isolated Codex and Claude sessions.

## Observed local compatibility

On 2026-11-28, an isolated local marketplace/plugin probe was run with Codex CLI 0.149.1 and Claude Code 2.1.197. Codex installed the disposable plugin, did not execute its untrusted startup hook, then executed its `startup`-matching hook with the one-invocation trust bypass; its `resume` matcher did not run. After approving the three known test hooks in the temporary profile, a fresh Codex session ran the startup hook without bypass. Claude loaded the disposable plugin with `--plugin-dir`, executed its `startup` hook, and, after explicit skill invocation, ran its skill-frontmatter `PreToolUse` hook for Bash but not its Write-only hook. Each host blocked a harmless Bash command when the plugin returned an explicit `PreToolUse` deny. These observations cover only those versions, events and test settings; they do not establish all handlers, other events, cloud behavior or cross-version compatibility.
