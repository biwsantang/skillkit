# Natural prompt authoring pilot — 2026-11-30

A fresh Codex CLI session using `gpt-6.1-terra` was asked to create a realistic
reusable prompt for diagnosing and fixing a failing repository test. It read
Skillkit 0.6.20's installed creator entry and prompt guidance, then produced a
task-centered `PROMPT.md` with arguments and illustrative example inputs.

With `AGENT_PROMPTS_CLI` explicitly set to the trusted local reference CLI, the
session inspected the local specification, validated its package and rendered
an example. The task was not run against a failing repository; this is one
observed authoring outcome, not proof of improved reliability or native skill
selection. Disposable fixture directories do not isolate home files or tools.

In two earlier unconfigured sessions the agent did not locate the available
validator and reported its format checks unverified. In the second, it produced
a package that an independent reference validation subsequently accepted. The
configured run does not prove that automatic discovery works without the
explicit environment variable. Further Claude runs were skipped per the user's
prior request.
