# Discovery Audit

Use this reference when creating, improving, renaming, splitting, merging, or
promoting an skill/plugin. Discovery audit keeps the runtime trigger,
plugin default prompt, prompt-library wording, and eval prompts aligned.

Discovery is a contract, not marketing copy. A future agent should find the
right skill for the right task without over-triggering on adjacent work.

## Audit Surfaces

Check these surfaces together:

- `SKILL.md` frontmatter `name` and single-line `description`.
- The first workflow paragraph and mandatory reference-loading rules.
- Plugin `.codex-plugin/plugin.json` `interface.defaultPrompt` when the plugin
  exposes a user-facing starting prompt.
- `agents/openai.yaml` when the skill has an agent-facing prompt surface.
- Prompt-library pages that invoke the plugin or skill.
- Lightweight eval prompts, including positive and negative trigger examples.
- README plugin/skill wording when the change affects public routing.

If these surfaces promise different behavior, fix the routing before adding
more instructions.

## Discovery Contract

Write or update a short contract for every new or materially changed skill:

| Field | Requirement |
| --- | --- |
| Should trigger | 2-4 realistic user prompts that must route here. |
| Implicit trigger | 1 non-obvious prompt that should route here even if the skill name is not used. |
| Should not trigger | 1-3 adjacent prompts that should route elsewhere or stay direct. |
| Keywords | High-signal phrases, file types, systems, tools, or domains. |
| Adjacent skills | Existing skills/plugins that overlap and how this one differs. |
| Runtime proof | Where the behavior lives: `SKILL.md`, reference, script, template, or eval. |

Keep the contract beside the changed skill at
`authoring/docs/<plugin>/<skill>.md`. It is maintainer evidence, not a runtime
reference: do not link it from the target `SKILL.md`. For tiny wording fixes,
it can stay in PR notes if no durable artifact is needed.

## Description Rules

- Start with the action and domain: "Create...", "Review...", "Maintain...",
  "Research...", "Generate...", or "Debug...".
- Include user phrases likely to appear in prompts, not only internal taxonomy.
  Natural-language alternatives in a description are not guaranteed command
  aliases; verify autocomplete, search and alias behavior in each target host.
- Name concrete file types, systems, platforms, or workflows when they are
  trigger-critical.
- Include negative routing only for real collision risks.
- Avoid broad standalone words such as "quality", "workflow", "automation",
  "best practices", or "agent" unless paired with the concrete task.

## Cross-Plugin Coupling Rules

- Do not reference sibling plugins from routine execution steps by default.
- Allow cross-plugin references only when they are necessary for correctness,
  safety, or an explicit optional handoff.
- Prefer canonical workflow wording, such as "handoff to the canonical
  Jira/spec workflow", when an exact skill name is not required.
- Put unavoidable sibling references in maintainer discovery contracts, "optional
  handoff" sections, or eval expectations rather than core instructions.
- When retiring a duplicate skill, delete the duplicate entrypoint directly and
  move any unique constants, templates, or scripts into the canonical owner.

## Default Prompt Rules

Plugin and agent default prompts should be usable starting actions. Prefer:

```text
Use $<skill-or-plugin> to <action> for <target>, preserving <key constraint>.
```

Avoid default prompts that only advertise the plugin. If the plugin bundles
several skills, the prompt should ask for routing or name the main workflow
family rather than implying one narrow skill.

## Eval Prompts

For discovery-sensitive changes, add these to the lightweight eval plan:

- Positive trigger: direct skill/plugin naming.
- Positive trigger: natural user wording without the exact skill name.
- Implicit trigger: related real-world task that should still route here.
- Adjacent negative: a similar prompt that should route to another skill.
- Over-trigger check: a broad prompt that should stay direct or ask for scope.

The eval expectation should name files or surfaces to inspect, not only "uses
the skill."

## Red Flags

- A new skill duplicates an existing skill because the old description was hard
  to discover.
- `description` says one thing and `defaultPrompt` points somewhere else.
- A prompt-library page invokes moved or renamed skills.
- Negative examples are absent for crowded plugin domains.
- The skill loads but the behavior promised in the trigger exists only in PR
  notes, not runtime files.
