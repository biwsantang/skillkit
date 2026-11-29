// Test-only transport. Every controller request stays in a temporary fixture;
// unexpected endpoints fail instead of reaching GitHub.
const fs = require("node:fs");
const crypto = require("node:crypto");
const file = process.env.RELEASE_TEST_STATE;
const state = JSON.parse(fs.readFileSync(file, "utf8"));
const endpoint = process.argv[3];
const method = process.argv[5];
const body = process.argv.includes("--input") ? JSON.parse(fs.readFileSync(0, "utf8")) : undefined;
state.calls.push({ endpoint, method, body });
function respond(value) {
  fs.writeFileSync(file, JSON.stringify(state));
  process.stdout.write(JSON.stringify(value));
  process.exit(0);
}
function fail(message) {
  fs.writeFileSync(file, JSON.stringify(state));
  process.stderr.write(message);
  process.exit(1);
}
if (endpoint.endsWith(`/git/ref/heads/${state.baseBranch || "main"}`)) respond({ object: { sha: state.main } });
if (endpoint.endsWith(`/git/ref/heads/${state.sourceBranch || "develop"}`)) respond({ object: { sha: state.source } });
if (endpoint.includes("/pulls?")) {
  const query = new URL(`https://fixture.invalid/${endpoint}`).searchParams;
  const base = query.get("base");
  const pulls = state.pulls.filter(pr => pr.state !== "closed" && (typeof pr.base === "string" ? pr.base : pr.base.ref) === base);
  const page = Number(query.get("page") || 1);
  respond(pulls.slice((page - 1) * 100, page * 100));
}
if (endpoint.includes("/contents/.release-plan.json?ref=")) {
  if (Object.hasOwn(state, "planResponse")) respond(state.planResponse);
  const sha = endpoint.split("?ref=")[1];
  if (!state.plans?.[sha]) fail("HTTP 404: release plan missing");
  respond({ encoding: "base64", content: Buffer.from(JSON.stringify(state.plans[sha])).toString("base64") });
}
if (/\/pulls\/\d+$/.test(endpoint)) {
  const pr = state.pulls.find(value => value.number === Number(endpoint.split("/").at(-1)));
  if (!pr) fail("HTTP 404: PR missing");
  if (state.changePrOnRead === pr.number && method === "GET") {
    state.changePrOnRead = null;
    pr.head.sha = "e".repeat(40);
  }
  if (method === "PATCH") {
    if (state.failClose) { state.failClose = false; fail("Simulated PR closure failure"); }
    Object.assign(pr, body);
  }
  respond({ ...pr, base: typeof pr.base === "string" ? { ref: pr.base } : pr.base });
}
if (endpoint.includes("/git/ref/heads/release/")) {
  const sha = state.refs?.[endpoint.split("/git/ref/heads/")[1]];
  if (!sha) fail("HTTP 404");
  respond({ object: { sha } });
}
if (endpoint.endsWith("/git/refs") && method === "POST") {
  const branch = body.ref.replace(/^refs\/heads\//, "");
  state.refs ||= {};
  if (state.refs[branch]) fail("HTTP 422: ref already exists");
  state.refs[branch] = body.sha;
  respond({ object: { sha: body.sha } });
}
if (endpoint === "graphql") {
  const input = body.variables.input;
  const branch = input.branch.branchName;
  if (input.expectedHeadOid !== state.refs?.[branch]) fail("Unexpected commit parent");
  state.commits += 1;
  const head = crypto.createHash("sha1").update(`${input.expectedHeadOid}:${state.commits}`).digest("hex");
  state.refs[branch] = head;
  state.plans ||= {};
  state.plans[head] = JSON.parse(Buffer.from(input.fileChanges.additions.find(value => value.path === ".release-plan.json").contents, "base64"));
  const after = structuredClone(state.before);
  state.blobs ||= {};
  for (const addition of input.fileChanges.additions) {
    const sha = crypto.createHash("sha1").update(addition.contents).digest("hex");
    state.blobs[sha] = addition.contents;
    const index = after.findIndex(entry => entry.path === addition.path);
    if (index >= 0) after.splice(index, 1);
    after.push({ path: addition.path, mode: "100644", type: "blob", sha });
  }
  const tree = crypto.createHash("sha1").update(JSON.stringify(after)).digest("hex");
  state.commitsBySha ||= {};
  state.commitsBySha[head] = { parents: [{ sha: input.expectedHeadOid }], tree: { sha: tree } };
  state.trees ||= {};
  state.trees[input.expectedHeadOid] = structuredClone(state.before);
  state.trees[tree] = after;
  respond({ data: { createCommitOnBranch: { commit: { oid: head } } } });
}
if (endpoint.includes("/git/commits/")) {
  const commit = state.commitsBySha?.[endpoint.split("/").at(-1)];
  if (!commit) fail("HTTP 404: commit missing");
  respond(commit);
}
if (endpoint.includes("/git/trees/")) {
  const tree = state.trees?.[endpoint.split("/git/trees/")[1].split("?")[0]];
  if (!tree) fail("HTTP 404: tree missing");
  respond({ truncated: false, tree });
}
if (endpoint.includes("/git/blobs/")) {
  const content = state.blobs?.[endpoint.split("/").at(-1)];
  if (!content) fail("HTTP 404: blob missing");
  respond({ encoding: "base64", content });
}
if (endpoint.endsWith("/pulls") && method === "POST") {
  if (state.failPr) { state.failPr = false; fail("Simulated PR creation failure"); }
  const number = Math.max(state.firstPrNumber || 0, ...state.pulls.map(pr => pr.number)) + 1;
  const sha = state.refs?.[body.head] || (body.head === (state.baseBranch || "main") ? state.main : undefined);
  if (!sha) fail("HTTP 422: head ref missing");
  const pr = { ...body, number, state: "open", head: { ref: body.head, sha, repo: { full_name: process.env.GITHUB_REPOSITORY } }, html_url: `https://github.com/${process.env.GITHUB_REPOSITORY}/pull/${number}` };
  state.pulls.push(pr);
  if (state.changeCreatedPrOnRead) { state.changePrOnRead = number; state.changeCreatedPrOnRead = false; }
  if (state.advanceMainOnPr) state.main = "b".repeat(40);
  respond(pr);
}
fail(`Unexpected API request: ${method} ${endpoint}`);
