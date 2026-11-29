# Evaluation isolation evidence and remaining work

The runner checks the structured host and runtime mount inventory before and
after execution, verifies network policy, probes both host reads and writes
with a sentinel, and checks whether the network policy changed after a run. It
also records the daemon SSH-forwarding setting before and after execution. `isolation_evidence` records
these as limited observations. The configuration digest compares observed inputs;
it is not an isolation fingerprint. The runner keeps credential boundary and
isolation fingerprint unknown and overall comparisons inconclusive.

On 2026-11-28, `sbx` v0.53.0 preflight passed for the Codex candidate and
baseline, with identical configuration digests. The host inspection also showed
OAuth and a configured MCP gateway. The daemon setting
`ssh.agentForwardingEnabled` was true and the host had an SSH agent socket. A
separate disposable sandbox shell did not observe an `SSH_AUTH_SOCK` socket;
that single check does not prove no forwarding or other access is possible.
Docker documents [SSH-agent forwarding](https://docs.docker.com/ai/sandboxes/security/isolation/)
and [host-managed MCP access](https://docs.docker.com/ai/sandboxes/mcp-gateway/).
Docker also documents [proxy-managed credentials and authentication exceptions](https://docs.docker.com/ai/sandboxes/configuration/credentials/).

Before allowing a conclusive isolation verdict, define and test a versioned
contract that covers: effective mounts; agent and workspace configuration;
provider authentication mode and its proxy; MCP server inventory and actual
reachable gateway capabilities; SSH-agent forwarding and reachable sockets;
network rules before and after; and host-read and host-write sentinel probes.
Establish how to inspect each property for the supported sandbox version and
host, fail closed when any property is unknown or changes, and include only
normalized, verified properties in the fingerprint. Exercise denied and
malformed states, candidate/baseline equivalence and teardown on real sandboxes.
The Codex selection trace and negative-case absence coverage remain separate
limitations even after sandbox isolation is established. Do not infer a pass
from a digest, `Secrets: none`, an unset environment variable, or a single probe.

The setting is not an effective-socket inventory: an enabled setting does not
prove that a key was reachable in a particular sandbox, and an unset socket
environment variable does not prove that no forwarding path exists. An unknown
or changed setting cannot establish isolation. The local v0.53.0 MCP listing
command does not accept a sandbox selector, so an empty global listing does not
prove the active capabilities of an individual gateway. The runner deliberately
does not change a machine-wide SSH setting to make an evaluation pass.

## Candidate and baseline verification

The same improvement-review fixture was run in separate candidate and no-skill
baseline sandboxes with Codex (`gpt-6.2-sol`) and Claude (`sonnet`). Each of the
four agent processes exited successfully and both declared artifact checks
passed. Structured mount inspection, host read/write sentinel, and network
policy checks passed; SSH-agent forwarding was enabled before and after each
run. The reported credential boundary and isolation fingerprint were unknown.
Selection coverage was unobserved, and Codex did not establish the observed
model identity. All four verdicts and both comparisons remain INCONCLUSIVE;
artifact checks do not prove skill activation or overall isolation. Reports are
retained under `authoring/results/skillkit/improve-skill/2026-11-28-isolation-*`.

## Sandbox v0.54.1 improvement

The runner omits `SSH_AUTH_SOCK` from every `sbx` client invocation and records
whether a daemon-wide fixed socket path is configured, without recording the
path. It does not change the host's global forwarding setting. A configured
fixed socket is treated as contamination; an unknown setting is not proof of
isolation. With local sandbox v0.54.1, structured inspection exposed a static
MCP gateway and an empty connected-server list. The runner now requires those
fields before execution and rechecks them afterwards; missing, dynamic or
nonempty gateway state fails closed. A disposable sandbox probe showed no SSH
socket and a static empty gateway. This does not prove the authentication proxy
or every possible effective socket, so no isolation fingerprint is issued.

The host sandbox was updated to v0.54.1 on 2026-11-28 to expose per-sandbox
MCP mode. New candidate/baseline runs checked a static, empty MCP gateway at
start and finish, omitted the client SSH socket, and observed the fixed socket
setting empty. Both Codex conditions passed their two artifact checks. Claude's
candidate failed both checks while its baseline passed. Both comparisons remain
inconclusive because native selection and credential isolation were not proved;
the Codex run also lacked observed model identity. The reports are
`authoring/results/skillkit/improve-skill/2026-11-28-isolation-v054-*.json`.
The reports summarize traces; they do not independently establish the contents
or behavior of the host authentication proxy.

The final v0.54.1 preflight rejected fixed or unknown SSH socket configuration
before model execution, omitted the client socket, and recorded the fixed socket
as empty for both conditions. Its report is
`authoring/results/skillkit/improve-skill/2026-11-28-isolation-v054-final-preflight.json`.
The separate v0.54.1 model comparisons are stored beside it. The final preflight
runs did not execute an agent and are not behavioral passes.

## Native selection telemetry probe

A local Codex 0.172.0 probe and a disposable sandbox probe explicitly invoked a
synthetic skill and observed `codex.skill_invocation` events with `explicit` and
`implicit` invocation types. The sandbox gateway was static and empty. A small
`codex_telemetry` adapter can reduce OTLP JSON to thread-matched skill names and
invocation types without retaining user or account metadata. `parse_trace`
accepts an optional supplied payload as a positive observation only; it does
not automatically collect telemetry, authenticate the sender, infer absence,
or promote the observation to selection. A collector reachable by a sandboxed
agent can be spoofed, and OTLP delivery is best-effort. Provider credentials,
proxy authentication, and the completeness and provenance of telemetry remain
unverified. See [Codex skill invocation logging](https://github.com/openai/codex/blob/main/codex-rs/otel/README.md)
and [Docker's credential boundary](https://docs.docker.com/ai/sandboxes/configuration/credentials/).

A later candidate/no-skill rerun on v0.54.1 again produced inconclusive reports
for both hosts. Codex passed the two artifact checks in both conditions; Claude's
candidate failed both while its baseline passed. Selection was unobserved and
the isolation fingerprint remained unavailable. This run used the normal JSON
trace adapter, not the experimental telemetry probe, because trusted collector
integration is not implemented. Reports are stored as
`authoring/results/skillkit/improve-skill/2026-11-28-telemetry-{codex,claude}.json`.
A fresh Codex JSON trace and a separate local OTLP probe were correlated by
thread ID through the installed adapter: both explicit and implicit events
appeared as sanitized, unverified observations, while `selected` remained
unknown. The temporary probe trace and telemetry files were deleted afterward.
This test does not establish an authenticated transport or event completeness.

## Host-side runtime observer

The host process now validates the daemon's structured runtime identity before
and after model execution: agent, digest-pinned kits, image digest, authentication
mode, sandbox version and daemon version. Missing fields fail closed; changed
identity marks a run contaminated. These snapshots come from the host-side
`sandboxd` interface and are not written inside the agent fixture. They establish
what the daemon reports at the two observation points, not continuous monitoring,
proxy OAuth passthrough behavior, or the origin or completeness of guest OTLP.
The observer deliberately keeps `proxy_boundary` as `UNKNOWN` even when the two
snapshots match. A host-side snapshot of `auth_mode` is not a credential
attestation. Guest telemetry remains untrusted because the sandboxed process can
reach its local collector and Docker grants agents broad in-sandbox privileges.

The host observer was exercised in candidate and baseline runs on both Codex
and Claude. The daemon-reported runtime identity remained unchanged in all four
runs, while the observer continued to report the proxy boundary as unknown.
Both Codex conditions passed their artifact checks; Claude candidate failed
both checks while its baseline passed. Skill selection was unobserved, so these
are not causal findings about the skill. All four runs and comparisons remained
inconclusive. Machine-readable summaries are retained as
`authoring/results/skillkit/improve-skill/2026-11-28-host-observer-{codex,claude}.json`.
