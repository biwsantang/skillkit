---
title: Skill ideas from prompt and document corrections
arguments:
  request: "Review these two exchanges and suggest what to package. In the prompt example review I had to ask twice for the actual response, with no Context or Possible Run wrapper. In the AGENTS.md review I said, 'you just append more section on and on, like in writing code too.' Skillkit already documents response-only prompt examples and has improve-skill for existing skill instructions. Give me ideas only."
---

I’d keep the example rule in Skillkit’s prompt-authoring guidance and try one
case before packaging “fold it in” as a skill.

| What came up | Where it belongs | How I’d check |
| --- | --- | --- |
| “Show me the actual response.” | An ordinary request is enough for a one-off preview. A reusable Agent Prompt could take the prompt and sample inputs if you ask for previews often. The authoring guide already owns what goes in an example file. | Given a release-notes prompt and sample inputs, the preview is the release notes themselves. A reader can open the example without seeing a preamble about a possible run. |
| “You just append more section on and on.” | Start with the existing owner for the file being changed. For a skill, use `skillkit:improve-skill`. Your code comparison suggests “fold it in” might be useful across formats, but this sample shows one instruction revision. | Give the agent an instruction document that already has a verification section and ask it to incorporate new evidence requirements. The new rule belongs in that section and the previous checks still apply. Repeat on a different kind of document before deciding whether a shared skill is useful. |

I’d revisit “fold it in” if the same integration problem shows up in another
real edit and the same method helps both.
