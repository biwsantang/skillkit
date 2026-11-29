# Python engineering conventions

Skillkit supports Python 3.10 and later. The pinned Ruff formatter uses a
100-character target and double-quoted strings; it handles indentation, imports
and ordinary layout. Line length is not a correctness rule for strings or other
content the formatter cannot wrap. Fixture inputs under `fixtures/` are not
reformatted because their original bytes may be part of a test.

Install the development environment with `just setup`. Use `just quality` for
formatting, lint and types, `just python-tests` for Python tests, and `just
verify` for the full repository workflow. See [contributing](contributing.md)
for prerequisites, hooks, coverage, packaging and release checks.

The tools are development dependencies, not runtime requirements. CI runs the
same static checks and the existing test suite. Ruff safe fixes may be applied
with `ruff check --fix`; inspect the diff and rerun checks. Unsafe fixes are not
enabled by default.

## Engineering review

- Prefer concrete functions and data structures; add abstractions when they own
  a real invariant or remove demonstrated duplication.
- Name concepts for their domain. Document public behavior, side effects and
  non-obvious constraints rather than narrating each line.
- Validate untrusted data at its boundary. Catch errors to recover or add useful
  context, and do not silently suppress failures without a reason.
- Test observable outcomes, failure modes and compatibility. Do not weaken a
  test to make a refactor pass or write assertions that merely repeat the code.
- Review changed code for unused paths, wrappers, speculative options and
  duplicated work. A static warning is a question, not proof: retain code that
  protects a contract, recovery path or real boundary.
- Use focused suppressions with a reason. `_UniqueLoader` derives from
  `yaml.SafeLoader`; its `S506` suppression preserves duplicate-key rejection
  while preventing arbitrary Python object construction.

The enforced Ruff rules cover correctness, import order, common bugs,
modernization, simplification, suppression hygiene and selected security
patterns. Complexity thresholds, blanket subprocess warnings and semantic
questions such as whether an abstraction is warranted are reviewed in context;
they are not claimed as automated guarantees. To review complexity candidates
without making a threshold a CI gate, run
`ruff check src/skillkit --select C90,PLR0912,PLR0913,PLR0915 --statistics`.
Overlapping findings should be investigated in context, not counted as distinct
defects. Type checking currently targets
`src/skillkit`; missing third-party type information is ignored and untyped
function bodies are not comprehensively checked. Expand the scope only when
its diagnostics can be acted on without weakening the gate.
