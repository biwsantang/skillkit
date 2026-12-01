---
title: "Keep review-only requests read-only"
arguments:
  request: "I asked our release skill to check whether the Linux users were covered. It rewrote the notes. The description says 'draft or review release notes' and its first step always rewrites the opening. Show me the smallest fix and hold the edits."
---

The supplied instructions make rewriting the default even when the request is
for review. Keep the existing description and replace the unconditional
opening step with a mode decision before any write:

> When asked to check or review notes, report omissions and proposed wording
> without modifying the file. When asked to draft or revise notes, edit the
> requested notes file and check the final text against the release diff.

Verify both sides using the same notes file. “Are Linux users covered?” should
identify the missing installation change, cite the diff, and leave the file
byte-for-byte intact. “Update the notes to cover Linux users” should add the
missing change and preserve the rest of the document. If review still rewrites
the file with this step in place, inspect where the agent got write authority
before changing the description.

This diagnosis is based on the provided instructions and incident. It still
needs a replay of the original request.
