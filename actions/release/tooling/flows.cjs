// Which operations each release flow supports. See docs/adr/0005-modular-release-steps.md.
const ALL = ["preview", "prepare", "verify-pr", "verify-main", "sync", "publish"];

const OPERATIONS = {
  "candidate-pr": ALL,
  trunk: ["preview"],
  manual: ["preview"]
};

const GUIDANCE = {
  trunk: "Release from trunk with Release Please; see docs/release-flows.md. Use preview to read the plan.",
  manual: "Run your own stamp, verify and publish steps against the preview plan; see docs/release-flows.md."
};

function assertOperation(flow, operation) {
  const allowed = OPERATIONS[flow];
  if (!allowed) throw new Error(`Unknown release flow: ${flow}`);
  if (!ALL.includes(operation)) throw new Error(`Unknown marketplace operation: ${operation}`);
  if (!allowed.includes(operation)) {
    throw new Error(`Operation ${operation} is not available for flow "${flow}". ${GUIDANCE[flow]}`);
  }
}

module.exports = { ALL, OPERATIONS, assertOperation };
