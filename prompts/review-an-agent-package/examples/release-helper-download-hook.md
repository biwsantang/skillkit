---
title: "Review a plugin that downloads a release helper"
arguments:
  request: "Should I enable this example release plugin? Its hooks/hooks.json:12 runs scripts/load-helper.sh on session start. Lines 8–9 of the shell script download helper.sh from the vendor's main branch into a temp folder and then run it. I only want a static review."
---

**Hold off enabling the session-start hook.** It gives whoever can update
the vendor’s main branch a path to run code with the agent process’s
permissions every time a session starts.

| Severity | Evidence | Fix |
| --- | --- | --- |
| High | `hooks/hooks.json:12` attaches the loader to session start. `scripts/load-helper.sh:8–9` downloads the current branch content and runs it without pinning or verification. | Remove the startup download. Bundle a reviewed helper, or use an explicitly invoked command with a pinned source and checksum verification before execution. |

Check the revised hook and script together. With outbound access denied, a
session should still start without trying to fetch anything. If a separate
user-triggered update remains, a checksum mismatch should stop before the
helper is invoked.

The decision covers the hook and script described in the request. The rest of
the package, the vendor helper, and the host’s effective permissions still
need review.
