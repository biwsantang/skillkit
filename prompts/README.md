# Skillkit prompts

Use these [Agent Prompts](https://github.com/biwsantang/agent-prompts-spec) for
recurring requests in the Skillkit workflow. Each package has a `PROMPT.md`
and an example showing the kind of response the request calls for.

| I want to… | Prompt | Skillkit routes |
| --- | --- | --- |
| Find the closest alternatives and decide what to borrow | [Find skill alternatives](find-skill-alternatives/PROMPT.md) | `find-skills`, `compare-skills` |
| Turn a recurring job into a scoped skill | [Design a new skill](design-a-new-skill/PROMPT.md) | `create-skill` |
| Fix a skill that keeps getting a request wrong | [Fix a skill misfire](fix-a-skill-misfire/PROMPT.md) | `improve-skill` |
| Take a specific technique from a known source | [Adapt an upstream technique](adapt-an-upstream-technique/PROMPT.md) | `adapt-skill` |
| Decide whether a change improved behavior | [Verify a skill change](verify-a-skill-change/PROMPT.md) | `evaluate-skill` |
| Decide whether to enable or publish a package | [Review an agent package](review-an-agent-package/PROMPT.md) | `review-security` |
| Consolidate overlapping skills and preserve their callers | [Consolidate plugin skills](consolidate-plugin-skills/PROMPT.md) | `improve-skill`, `evaluate-skill` |
| Find an upstream technique and try it against a baseline | [Trial a community skill](trial-a-community-skill/PROMPT.md) | `find-skills`, `compare-skills`, `adapt-skill`, `evaluate-skill` |
| Design a new skill and assess its publication surface | [Prepare a new skill for release](prepare-a-new-skill-for-release/PROMPT.md) | `create-skill`, `review-security` |

Skillkit enables `lint.require-prompt-coverage` in `.skillkit.json`. The
marketplace check counts each repository package at `prompts/<name>/PROMPT.md`
once per declared `plugin:skill` reference and requires two for every skill.
Use the reference validator for package validity and behavior cases for the
actual contribution of each skill.

## Use a package

Choose the directory for your task. Set `AGENT_PROMPTS_CLI` to the trusted
reference CLI from a pinned Agent Prompts checkout with its dependencies
installed. Put your request in a JSON file such as `values.json`:

```json
{
  "request": "Before I add another spacing skill, check what UIKit already covers. Find the closest public alternatives and tell me what is worth borrowing and how we would test it."
}
```

```sh
skillkit prompt validate prompts/find-skill-alternatives
skillkit prompt render prompts/find-skill-alternatives --args values.json
skillkit prompt examples prompts/find-skill-alternatives
```

Send the rendered request to your agent with the target checkout and relevant
skills available. You can optionally check capability references before sending
it with `skillkit prompt resolve <package> --inventory inventory.json`. Use an
inventory from the intended session or fixture. If a referenced capability
is missing, read the prompt's fallback and check that you have enough source
access to proceed. An ambiguous capability needs disambiguation before use.

Use this source catalog to select packages. In the tested Codex CLI and
Claude Code versions, the plugin skills appeared in native discovery and the
`PROMPT.md` packages did not. The [cross-host evaluation](../authoring/results/prompts/2026-12-01-codex-claude-behavior.md)
documents the explicit render-and-run workflow. The
[UIKit pilot](../authoring/results/prompts/find-skill-alternatives/2026-12-01-uikit-pilot.md)
also covers the missing-comparison fallback.
