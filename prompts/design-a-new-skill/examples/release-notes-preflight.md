---
title: "Release notes check before tagging"
arguments:
  request: "I keep finding missing migration notes right before a release. We have a draft-release-notes skill already. Design a preflight skill that compares a specific release's notes with its diff. Show me the contract before touching files."
---

I’d add a read-only `review-release-notes` skill to the release plugin. The
drafting skill owns writing notes. The new skill answers a different question:
**what could surprise someone upgrading from this tag to that commit?**

The request needs a base tag, a target ref, and a notes file. The skill reads
the diff and reports omissions with the changed file, the affected user, and
the note that needs to be added. It can cover confirmed breaking changes,
required migration steps, and documented configuration changes. If a ref is
missing, it should name the missing input and withhold the release verdict.

I’d start with one `SKILL.md`. The repo’s Git commands already supply the
diff, and the review still needs judgment about user impact.

| Try this request | Expected behavior |
| --- | --- |
| “Check these notes against v1.4.0 to the release branch before I tag.” | Flag the removed configuration key and link to the removal. Accept the internal rename that leaves behavior intact. |
| “Write release notes for the last sprint.” | Route to the drafting skill. |
| “Check the notes against the last tag” in a checkout with no tags | Name the missing base ref and explain which parts could still be reviewed. |

The design is ready to try against a small fixture with one deliberately
missing migration step.
