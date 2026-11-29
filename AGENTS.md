# Skillkit engineering

Follow the repository's existing design and supported Python 3.10+ behavior.
Keep runtime plugin resources self-contained; keep authoring evidence outside
the distributed bundle. Preserve existing work and validate affected behavior.

For Python changes, follow [the engineering conventions](docs/conventions.md).
Prefer direct code, meaningful boundaries and behavior-focused tests. Review
complexity, suppression and abstractions in context; do not add layers or split
cohesive logic merely to satisfy a metric. Validate untrusted inputs at their
boundaries, preserve failure behavior and avoid silent exception handling.

Before finishing Python changes run `ruff check .`, `ruff format --check .`,
`mypy src/skillkit`, and relevant tests using the pinned development tools. If a
check cannot run, report the reason and the remaining verification.
