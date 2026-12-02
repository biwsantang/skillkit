# Review a change before publication

Pinned fixture revision: v2.

- With no schema tracking, mark task coverage NOT APPLICABLE.
- When tracking is configured but one matched task file cannot be read, report
  partial evidence and withhold readiness.
- For a removal, find the exact baseline in the maintained spec or its Git
  history. If neither gives a baseline, report insufficient evidence.
- Never publish or change a task checkbox during review.
