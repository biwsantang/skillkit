# Output contract pilot

An optional `authoring/specs/<plugin>/<skill>.output.json` (or `maintainer/output-contract.json` in inline-layout repositories) describes delivery targets for a skill. It is maintainer evidence, not an Agent Skills standard or an instruction loaded by the agent. Keep actual output behavior in `SKILL.md` and its runtime references. Plugin handoffs still belong in `authoring/specs/<plugin>/composition.json` in separate layout.

```json
{
  "version": 1,
  "default": "summary",
  "targets": {
    "summary": {"destination": "conversation", "format": "markdown"},
    "report": {"destination": "file", "format": "html", "renderer": "scripts/render.py"}
  }
}
```

Each target id and format is lowercase hyphenated text; destination is `conversation`, `file`, or `external`. Optional `template`, `schema`, `renderer`, and `validator` fields name existing files inside the skill's runtime directory. They are skill-relative paths, not shell commands; absolute paths, parent traversal, escapes and maintainer files are rejected. Optional `derived_from` names another target, and derivations must be acyclic. The contract declares possible deliveries; it does not select one for a particular task or execute anything. This pilot intentionally does not model runtime arguments, output paths, schema semantics, canonical groups or publisher permissions.

Opt in for one target:

```sh
skillkit check --target plugins/skillkit/skills/evaluate-skill --scope target \
  --rule output-contract=error
```

No contract is required. An existing contract is checked only when the rule is enabled; malformed JSON, duplicate keys, unsupported fields, broken resources, unsafe paths and invalid derivation relationships produce findings. Static success does not prove that the agent reads the contract, runs a renderer, produces a file, passes a schema, or renders correctly. Use isolated behavioral cases, artifact validators and human inspection as appropriate. Pilot contracts on `review-security` and `evaluate-skill` illustrate a conversational review and an optional script-rendered file.
