import { execFileSync } from "node:child_process";
import { configuration } from "./config.cjs";
import fs from "node:fs";
import { resolve, ancestor, readJson, changedPlugins } from "./git.cjs";

// gh transports JSON on stdin. Commit messages, notes, and file contents never
// become shell code. GraphQL commits are GitHub-signed; protected branches are
// changed only by reviewed PR merges.
function api(endpoint, method = "GET", body) {
  const args = ["api", endpoint, "--method", method];
  if (body) args.push("--input", "-");
  return JSON.parse(execFileSync("gh", args, { encoding: "utf8", maxBuffer: 8 * 1024 * 1024, input: body ? JSON.stringify(body) : undefined }));
}

const repository = process.env.GITHUB_REPOSITORY;
if (!/^[\w.-]+\/[\w.-]+$/.test(repository || "")) throw new Error("GITHUB_REPOSITORY is required");
if (!process.env.GH_TOKEN) throw new Error("GH_TOKEN is required; release workflows supply the built-in GITHUB_TOKEN");
const cwd = process.cwd();
const config = configuration(cwd);
const repoPath = `repos/${repository}`;

function openPulls(base) {
  const pulls = [];
  for (let page = 1; ; page += 1) {
    const batch = api(`${repoPath}/pulls?state=open&base=${base}&per_page=100&page=${page}`);
    pulls.push(...batch);
    if (batch.length < 100) return pulls;
  }
}

function reportPr(pr) {
  if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `pull-request-url=${pr.html_url}\n`);
}

function openPr(base, head, title, body) {
  const existing = openPulls(base).find(pr => pr.head.ref === head && pr.head.repo?.full_name === repository);
  if (existing) { reportPr(existing); console.log(`Existing PR: ${existing.html_url}`); return existing; }
  const pr = api(`${repoPath}/pulls`, "POST", { base, head, title, body });
  reportPr(pr);
  console.log(`Created PR: ${pr.html_url}`);
  return pr;
}

function supersededCandidates(plan, head) {
  return openPulls(config.releaseBranch).filter(pr => {
    if (pr.head.repo?.full_name !== repository || !pr.head.ref.startsWith(config.candidatePrefix)) return false;
    // Exclude legacy manifest-bump branches and unrelated PRs.
    return /^\d+\.\d+\.\d+-[0-9a-f]{12}$/.test(pr.head.ref.slice(config.candidatePrefix.length)) && pr.head.ref !== head;
  }).map(pr => {
    const file = api(`${repoPath}/contents/.release-plan.json?ref=${pr.head.sha}`);
    if (file?.encoding !== "base64" || typeof file.content !== "string" || !file.content) {
      throw new Error(`Cannot read release plan for candidate: ${pr.html_url}`);
    }
    let previous;
    try { previous = JSON.parse(Buffer.from(file.content, "base64").toString("utf8")); }
    catch { throw new Error(`Invalid release plan JSON for candidate: ${pr.html_url}`); }
    if (previous?.schemaVersion !== 1 || !/^[0-9a-f]{40}$/.test(previous.sourceSha) ||
        pr.head.ref !== `${config.candidatePrefix}${previous.releaseVersion}-${previous.sourceSha.slice(0, 12)}`) {
      throw new Error(`Invalid release plan for candidate: ${pr.html_url}`);
    }
    if (!ancestor(cwd, previous.sourceSha, plan.sourceSha)) {
      throw new Error(`Existing release candidate has newer or unrelated source history; prepare the latest source: ${pr.html_url}`);
    }
    return pr;
  });
}

function closeSuperseded(candidates, replacement, expectedHead, plan) {
  if (!candidates.length) return;
  // A PR-creation failure never reaches cleanup. Check that the replacement is
  // still open and unchanged before retiring older PRs.
  const current = api(`${repoPath}/pulls/${replacement.number}`);
  if (current.state !== "open" || current.head.sha !== expectedHead ||
      current.head.repo?.full_name !== repository || current.base.ref !== config.releaseBranch) {
    throw new Error("Replacement PR changed; existing release candidates remain open");
  }
  if (api(`${repoPath}/git/ref/heads/${config.releaseBranch}`).object.sha !== plan.baseSha) {
    throw new Error("main changed; existing release candidates remain open");
  }
  for (const candidate of candidates) {
    const old = api(`${repoPath}/pulls/${candidate.number}`);
    if (old.state !== "open") continue;
    if (old.head.sha !== candidate.head.sha || old.head.repo?.full_name !== repository || old.base.ref !== config.releaseBranch) {
      throw new Error(`Release candidate changed; inspect it before closing: ${old.html_url}`);
    }
    // One update both links and closes the old PR. Retry cleanup by reusing the
    // replacement; never rewrite or delete either candidate branch.
    api(`${repoPath}/pulls/${old.number}`, "PATCH", {
      state: "closed",
      body: `${old.body || ""}\n\nSuperseded by ${replacement.html_url}, prepared from integration snapshot \`${plan.sourceSha}\`. Review and merge the replacement instead.`
    });
    console.log(`Superseded PR: ${old.html_url} → ${replacement.html_url}`);
  }
}

function syncMain() {
  const main = api(`${repoPath}/git/ref/heads/${config.releaseBranch}`).object.sha;
  const develop = api(`${repoPath}/git/ref/heads/${config.integrationBranch}`).object.sha;
  resolve(cwd, main); resolve(cwd, develop);
  if (ancestor(cwd, main, develop)) { console.log(`${config.integrationBranch} already contains ${config.releaseBranch}`); return; }
  openPr(config.integrationBranch, config.releaseBranch, `${config.commitPrefix}: sync ${config.releaseBranch} into ${config.integrationBranch}`, [
    "## The Purpose and Context",
    "Bring the published marketplace versions and any main-only fixes back into integration.",
    `Published ${config.releaseBranch}: \`${main}\`. Integration at preparation: \`${develop}\`.`,
    "Merge with a **merge commit** to preserve release ancestry. This PR does not publish a release.",
    "For PRs created with GITHUB_TOKEN, a maintainer with repository write access must select **Approve workflows to run** before validation can run. Wait for required checks and review before merging.",
    "## Checklist",
    "- [x] Describe what you are trying to do with this PR",
    "- [ ] All Action Plan or Check was Pass",
    "- [ ] Required marketplace and security checks pass before merge"
  ].join("\n\n"));
}

if (process.argv[2] === "sync") {
  syncMain();
} else if (process.argv[2] === "prepare") {
  const result = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
  if (result.status === "needs-sync") {
    syncMain();
    console.log("Merge the synchronization PR, then prepare the release again");
  } else if (result.status === "no-release") {
    console.log("No releasable skills changes; no PR or version bump");
  } else if (result.status === "ready") {
    const plan = result.plan;
    if (plan.schemaVersion !== 1 || !/^\d+\.\d+\.\d+$/.test(plan.releaseVersion) ||
        !/^v\d+\.\d+\.\d+$/.test(plan.previousTag) ||
        ![plan.baseSha, plan.sourceSha].every(sha => /^[0-9a-f]{40}$/.test(sha)) ||
        !Array.isArray(plan.changedPlugins) || !plan.changedPlugins.every(name => /^[a-z][a-z0-9-]{0,63}$/.test(name))) {
      throw new Error("Invalid candidate plan");
    }
    if (!ancestor(cwd, plan.baseSha, plan.sourceSha) || !ancestor(cwd, resolve(cwd, plan.previousTag), plan.baseSha)) {
      throw new Error("Invalid candidate ancestry; synchronize main before preparing");
    }
    if (JSON.stringify(changedPlugins(cwd, plan.previousTag, plan.sourceSha)) !== JSON.stringify(plan.changedPlugins)) {
      throw new Error("Candidate plugin inventory differs from source");
    }
    const currentBase = api(`${repoPath}/git/ref/heads/${config.releaseBranch}`).object.sha;
    if (currentBase !== plan.baseSha) throw new Error("main changed during preparation; rerun to calculate a fresh release");
    const head = `${config.candidatePrefix}${plan.releaseVersion}-${plan.sourceSha.slice(0, 12)}`;
    const superseded = supersededCandidates(plan, head);
    const additions = [{ path: ".release-plan.json", contents: Buffer.from(JSON.stringify(plan, null, 2) + "\n").toString("base64") }];
    for (const name of plan.changedPlugins) {
      for (const kind of [".codex-plugin", ".claude-plugin"]) {
        const file = `${config.pluginDirectory}/${name}/${kind}/plugin.json`;
        const manifest = readJson(cwd, plan.sourceSha, file);
        manifest.version = plan.releaseVersion;
        additions.push({ path: file, contents: Buffer.from(JSON.stringify(manifest, null, 2) + "\n").toString("base64") });
      }
    }
    // A deterministic branch makes retries recoverable without force-pushing
    // a reviewed candidate. A partial creation is resumed only at its source SHA.
    let ref;
    try { ref = api(`${repoPath}/git/ref/heads/${head}`); }
    catch (error) { if (!error.stderr?.toString().includes("404")) throw error; }
    if (!ref) ref = api(`${repoPath}/git/refs`, "POST", { ref: `refs/heads/${head}`, sha: plan.sourceSha });
    if (ref.object.sha === plan.sourceSha) {
      const commit = api("graphql", "POST", {
        query: "mutation($input: CreateCommitOnBranchInput!) { createCommitOnBranch(input: $input) { commit { oid } } }",
        variables: { input: {
          branch: { repositoryNameWithOwner: repository, branchName: head },
          expectedHeadOid: plan.sourceSha,
          message: { headline: `${config.commitPrefix}: prepare marketplace ${plan.releaseVersion}` },
          fileChanges: { additions }
        } }
      });
      if (!commit.data?.createCommitOnBranch?.commit?.oid) throw new Error(`Signed release commit failed: ${JSON.stringify(commit.errors)}`);
      ref.object.sha = commit.data.createCommitOnBranch.commit.oid;
    } else {
      // Recover a signed commit created before a PR-creation failure. Compare
      // every addition and parent through the API before accepting the branch.
      const commit = api(`${repoPath}/git/commits/${ref.object.sha}`);
      if (commit.parents.length !== 1 || commit.parents[0].sha !== plan.sourceSha) throw new Error("Candidate branch was modified; inspect it manually");
      const tree = api(`${repoPath}/git/trees/${commit.tree.sha}?recursive=1`);
      if (tree.truncated) throw new Error("Candidate tree response was truncated");
      const baseTree = api(`${repoPath}/git/trees/${plan.sourceSha}?recursive=1`);
      if (baseTree.truncated) throw new Error("Source tree response was truncated");
      const before = new Map(baseTree.tree.filter(entry => entry.type !== "tree").map(entry => [entry.path, `${entry.mode}:${entry.sha}`]));
      const after = new Map(tree.tree.filter(entry => entry.type !== "tree").map(entry => [entry.path, `${entry.mode}:${entry.sha}`]));
      const allowed = new Set(additions.map(addition => addition.path));
      for (const file of new Set([...before.keys(), ...after.keys()])) {
        if (before.get(file) !== after.get(file) && !allowed.has(file)) throw new Error(`Unexpected candidate change: ${file}`);
      }
      for (const addition of additions) {
        const value = after.get(addition.path);
        if (!value?.startsWith("100644:")) throw new Error(`Unexpected candidate file mode: ${addition.path}`);
        const blob = api(`${repoPath}/git/blobs/${value.slice(7)}`);
        if (Buffer.from(blob.content, "base64").toString("base64") !== addition.contents) throw new Error(`Candidate content differs: ${addition.path}`);
      }
    }
    // Recheck immediately before opening the PR; validation repeats this check.
    if (api(`${repoPath}/git/ref/heads/${config.releaseBranch}`).object.sha !== plan.baseSha) throw new Error("main changed; do not merge this candidate, prepare again");
    const replacement = openPr(config.releaseBranch, head, `${config.commitPrefix}: publish marketplace ${plan.releaseVersion}`, [
      "## The Purpose and Context",
      `Promote reviewed integration snapshot \`${plan.sourceSha}\` and prepare plugin manifests for **${plan.releaseVersion}** before tagging.`,
      `Main baseline: \`${plan.baseSha}\`. Previous release: \`${plan.previousTag}\`.`,
      `Changed plugins: ${plan.changedPlugins.map(name => `\`${name}\``).join(", ") || "none (repository tooling/documentation release)"}.`,
      "Merge with a **merge commit**. Do not squash or rebase the promotion; the publisher verifies source ancestry and prepared versions.",
      "For PRs created with GITHUB_TOKEN, a maintainer with repository write access must select **Approve workflows to run** before validation can run. Wait for required checks and review before merging.",
      "## Release Notes", result.notes,
      "## Checklist",
      "- [x] Describe what you are trying to do with this PR",
      "- [ ] All Action Plan or Check was Pass",
      "- [ ] Review the selected skill behavior and release notes",
      "- [ ] Marketplace, release-plan, and security checks pass before merge"
    ].join("\n\n"));
    closeSuperseded(superseded, replacement, ref.object.sha, plan);
  } else throw new Error("Unknown preparation result");
} else throw new Error("Usage: node scripts/release/github.mjs prepare <result.json> | sync");
