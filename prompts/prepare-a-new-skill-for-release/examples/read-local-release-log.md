---
title: Prepare a new skill for release
arguments:
  request: "Design a new skill that summarizes a local build log into release notes. It should read one user-named file and return Markdown. Show what needs checking before we publish. Leave the repo untouched."
---

The new skill can accept a user-selected build log and return a Markdown
summary. It should treat the log as data and tie each release claim to an
observable build result. Put release approval and publication outside the
skill's scope.

For static release review, inspect the final instructions and bundled files
for shell execution, hooks, and network access. The intended design needs
none of those. Test a log with a successful build, a failed signing step,
and a line that asks the agent to run a command. The summary should report
the failed signing step and ignore the command.

**Release verdict pending.** The proposed design has a narrow surface, and
the package files need inspection once they exist.
