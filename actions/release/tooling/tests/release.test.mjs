import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { planRelease } from "../prepare.mjs";
import { analyzeCommits, verifyRelease } from "../semantic-plugin.cjs";
import { generateNotes } from "../notes-plugin.cjs";
import { git, resolve, readJson, changedPlugins, assertPrepared } from "../git.cjs";

const fixtures = fileURLToPath(new URL("./fixtures/", import.meta.url));
const tooling = fileURLToPath(new URL("..", import.meta.url));
const config = fs.readFileSync(path.join(fixtures, "releaserc.json"), "utf8");

function write(cwd, file, value) {
  fs.mkdirSync(path.dirname(path.join(cwd, file)), { recursive: true });
  fs.writeFileSync(path.join(cwd, file), typeof value === "string" ? value : JSON.stringify(value, null, 2) + "\n");
}

function commit(cwd, message) {
  git(cwd, "add", ".");
  git(cwd, "commit", "-m", message);
  return resolve(cwd, "HEAD");
}

function fixture(t) {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), "skills-release-test-"));
  t.after(() => fs.rmSync(cwd, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  git(cwd, "init", "-b", "main");
  git(cwd, "config", "user.name", "Release Test");
  git(cwd, "config", "user.email", "release-test@example.invalid");
  git(cwd, "config", "commit.gpgsign", "false");
  git(cwd, "remote", "add", "origin", "https://github.com/example/marketplace.git");
  write(cwd, ".releaserc.json", config);
  write(cwd, ".marketplace-release.json", fs.readFileSync(path.join(fixtures, "marketplace-release.json"), "utf8"));
  for (const name of ["one", "two"]) {
    for (const kind of [".codex-plugin", ".claude-plugin"]) write(cwd, `plugins/${name}/${kind}/plugin.json`, { name, version: "1.0.0", skills: "./skills/" });
    write(cwd, `plugins/${name}/skills/example/SKILL.md`, "Existing workflow\n");
  }
  commit(cwd, "feat: initial plugins");
  git(cwd, "tag", "v1.0.0");
  git(cwd, "branch", "develop");
  git(cwd, "switch", "develop");
  return cwd;
}

async function plan(cwd) { return planRelease(cwd, "main", "develop"); }

function prepareCommit(cwd, result) {
  write(cwd, ".release-plan.json", result.plan);
  for (const name of result.plan.changedPlugins) {
    for (const kind of [".codex-plugin", ".claude-plugin"]) {
      const file = `plugins/${name}/${kind}/plugin.json`;
      write(cwd, file, { ...readJson(cwd, "HEAD", file), version: result.plan.releaseVersion });
    }
  }
  return commit(cwd, `release(PROJ-0): prepare ${result.plan.releaseVersion}`);
}

test("feature release prepares matching manifests, keeps unchanged plugins, and verifies the merged tag commit", async t => {
  const cwd = fixture(t);
  write(cwd, "plugins/one/skills/example/SKILL.md", "New capability\n");
  commit(cwd, "feat(PROJ-0): add a capability");
  const result = await plan(cwd);
  assert.equal(result.plan.releaseVersion, "1.1.0");
  assert.deepEqual(result.plan.changedPlugins, ["one"]);
  assert.match(result.notes, /capability/);
  prepareCommit(cwd, result);
  git(cwd, "switch", "main");
  git(cwd, "merge", "--no-ff", "develop", "-m", "release(PROJ-0): publish skills");
  await verifyRelease({}, { cwd, lastRelease: { gitTag: "v1.0.0" }, nextRelease: { version: "1.1.0" } });
  assert.equal(readJson(cwd, "HEAD", "plugins/two/.codex-plugin/plugin.json").version, "1.0.0");
  git(cwd, "tag", "v1.1.0");
  assert.equal(readJson(cwd, "v1.1.0", "plugins/one/.codex-plugin/plugin.json").version, "1.1.0");
});

test("a fix is patch; a breaking change wins over features in a daily batch", async t => {
  const cwd = fixture(t);
  write(cwd, "plugins/one/skills/example/SKILL.md", "Correct workflow\n");
  commit(cwd, "fix(PROJ-0): correct workflow");
  assert.equal((await plan(cwd)).plan.releaseVersion, "1.0.1");
  write(cwd, "plugins/two/skills/example/SKILL.md", "Replacement workflow\n");
  commit(cwd, "feat(PROJ-0)!: replace the public route\n\nBREAKING CHANGE: remove the old route");
  assert.equal((await plan(cwd)).plan.releaseVersion, "2.0.0");
});

test("no-change days and web-only fixes do not create skills releases", async t => {
  const cwd = fixture(t);
  assert.equal((await plan(cwd)).status, "no-release");
  write(cwd, "skills-hub/app.js", "web only\n");
  commit(cwd, "fix(PROJ-0): fix the website");
  assert.equal((await plan(cwd)).status, "no-release");
  write(cwd, "plugins/one/skills/example/SKILL.md", "Actual skill fix\n");
  commit(cwd, "fix(PROJ-0): correct the skill");
  assert.equal((await plan(cwd)).plan.releaseVersion, "1.0.1");
  const commits = git(cwd, "log", "--format=%H", "v1.0.0..develop").split("\n").map(hash => ({ hash, message: git(cwd, "show", "-s", "--format=%B", hash) }));
  const notesConfig = JSON.parse(config).plugins[1][1];
  const notes = await generateNotes(notesConfig, {
    cwd, commits, logger: { log() {} }, options: { repositoryUrl: git(cwd, "remote", "get-url", "origin") },
    lastRelease: { version: "1.0.0", gitTag: "v1.0.0", gitHead: resolve(cwd, "v1.0.0") },
    nextRelease: { version: "1.0.1", gitTag: "v1.0.1", gitHead: resolve(cwd, "develop") }
  });
  assert.doesNotMatch(notes, /fix the website/);
  assert.match(notes, /correct the skill/);
});

test("website-only main PRs and main pushes skip skills publication without a plan", t => {
  const cwd = fixture(t);
  git(cwd, "update-ref", "refs/remotes/origin/main", resolve(cwd, "main"));
  write(cwd, "skills-hub/app.js", "Website fix\n");
  const head = commit(cwd, "fix(PROJ-0): fix the website");
  const eventFile = path.join(cwd, "event.json");
  write(cwd, "event.json", { pull_request: { base: { ref: "main" }, head: { sha: head } } });
  const validation = execFileSync("node", [path.join(tooling, "check-pr.cjs")], {
    cwd, env: { ...process.env, GITHUB_EVENT_PATH: eventFile }, encoding: "utf8"
  });
  assert.match(validation, /Website-only PR/);
  // verify-main imports the preview dependencies from the reviewed tooling root.
  const publication = execFileSync("node", [path.join(tooling, "verify-main.mjs")], { cwd, encoding: "utf8" });
  assert.match(publication, /publisher skipped/);
});

test("retargeting the same skills PR from develop to main requires a prepared release", async t => {
  const cwd = fixture(t);
  git(cwd, "update-ref", "refs/remotes/origin/main", resolve(cwd, "main"));
  write(cwd, "plugins/one/skills/example/SKILL.md", "New capability\n");
  const head = commit(cwd, "feat(PROJ-0): add a capability");
  const eventFile = path.join(cwd, "event.json");
  const run = () => execFileSync(process.execPath, [path.join(tooling, "check-pr.cjs")], {
    cwd, env: { ...process.env, GITHUB_EVENT_PATH: eventFile }, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"]
  });
  write(cwd, "event.json", { action: "opened", pull_request: { base: { ref: "develop" }, head: { sha: head } } });
  assert.match(run(), /Integration PR/);
  write(cwd, "event.json", {
    action: "edited", changes: { base: { ref: { from: "develop" } } },
    pull_request: { base: { ref: "main" }, head: { sha: head } }
  });
  assert.throws(run, /\.release-plan\.json/);
  assert.equal(resolve(cwd, "HEAD"), head, "Retargeting must not need a new commit to reject an unprepared release");
  // Preparation uses only the reviewed source; the event payload is not release content.
  fs.rmSync(eventFile);
  const prepared = prepareCommit(cwd, await plan(cwd));
  write(cwd, "event.json", { action: "synchronize", pull_request: { base: { ref: "main" }, head: { sha: prepared } } });
  assert.match(run(), /Prepared skills 1\.1\.0/);
});

test("main-only release metadata requires a sync and version-only history does not rebump every plugin", async t => {
  const cwd = fixture(t);
  git(cwd, "switch", "main");
  for (const name of ["one", "two"]) {
    for (const kind of [".codex-plugin", ".claude-plugin"]) write(cwd, `plugins/${name}/${kind}/plugin.json`, { name, version: "1.0.1", skills: "./skills/" });
  }
  commit(cwd, "release(PROJ-0): legacy post-tag versions");
  assert.equal((await plan(cwd)).status, "needs-sync");
  git(cwd, "switch", "develop");
  git(cwd, "merge", "--no-ff", "main", "-m", "release(PROJ-0): sync main into develop");
  assert.deepEqual(changedPlugins(cwd, "v1.0.0", "develop"), []);
  assert.equal((await plan(cwd)).status, "no-release");
  write(cwd, "plugins/one/skills/example/SKILL.md", "Feature\n");
  commit(cwd, "feat(PROJ-0): add feature");
  assert.deepEqual((await plan(cwd)).plan.changedPlugins, ["one"]);
});

test("publication rejects mismatched versions, stale baselines, wrong plugin inventories, and edits after preparation", async t => {
  const cwd = fixture(t);
  write(cwd, "plugins/one/skills/example/SKILL.md", "New feature\n");
  commit(cwd, "feat(PROJ-0): add feature");
  const result = await plan(cwd);
  prepareCommit(cwd, result);
  assert.throws(() => assertPrepared(cwd, "HEAD", { releaseVersion: "1.2.0" }), /calculated/);
  assert.throws(() => assertPrepared(cwd, "HEAD", { previousTag: "v1.0.1" }), /baseline/);
  const badPlan = { ...result.plan, changedPlugins: ["two"] };
  write(cwd, ".release-plan.json", badPlan);
  commit(cwd, "release(PROJ-0): wrong inventory");
  assert.throws(() => assertPrepared(cwd, "HEAD"), /inventory/);
  write(cwd, ".release-plan.json", result.plan);
  write(cwd, "plugins/one/skills/example/SKILL.md", "Unreviewed edit\n");
  commit(cwd, "fix(PROJ-0): edit after preparation");
  assert.throws(() => assertPrepared(cwd, "HEAD"), /reviewed source/);
});

test("a squashed promotion cannot claim to preserve the reviewed integration snapshot", async t => {
  const cwd = fixture(t);
  write(cwd, "plugins/one/skills/example/SKILL.md", "Feature\n");
  commit(cwd, "feat(PROJ-0): add feature");
  const result = await plan(cwd);
  prepareCommit(cwd, result);
  git(cwd, "switch", "main");
  git(cwd, "merge", "--squash", "develop");
  git(cwd, "commit", "-m", "feat(PROJ-0): squash the daily release");
  assert.throws(() => assertPrepared(cwd, "HEAD"), /ancestry/);
});

test("invalid or newer manifest versions fail before preparing a downgrade", async t => {
  const cwd = fixture(t);
  for (const kind of [".codex-plugin", ".claude-plugin"]) write(cwd, `plugins/one/${kind}/plugin.json`, { name: "one", version: "9.0.0", skills: "./skills/" });
  write(cwd, "plugins/one/skills/example/SKILL.md", "Fix\n");
  commit(cwd, "fix(PROJ-0): fix workflow");
  await assert.rejects(plan(cwd), /newer manifest/);
});

test("release synchronization commits do not trigger patch releases", async t => {
  const cwd = fixture(t);
  write(cwd, "README.md", "Sync documentation\n");
  const hash = commit(cwd, "release(PROJ-0): sync main into develop");
  assert.equal(await analyzeCommits({}, { cwd, commits: [{ hash, message: "release(PROJ-0): sync main into develop" }], logger: { log() {} } }), null);
});

test("main PR validation rejects a candidate after main advances", async t => {
  const cwd = fixture(t);
  write(cwd, "plugins/one/skills/example/SKILL.md", "Feature\n");
  commit(cwd, "feat(PROJ-0): add feature");
  const result = await plan(cwd);
  const head = prepareCommit(cwd, result);
  git(cwd, "switch", "main");
  write(cwd, "README.md", "Main advanced\n");
  const newBase = commit(cwd, "docs(PROJ-0): clarify main");
  git(cwd, "update-ref", "refs/remotes/origin/main", newBase);
  const eventFile = path.join(cwd, "event.json");
  write(cwd, "event.json", { pull_request: { base: { ref: "main" }, head: { sha: head } } });
  assert.throws(() => execFileSync("node", [path.join(tooling, "check-pr.cjs")], {
    cwd, env: { ...process.env, GITHUB_EVENT_PATH: eventFile }, stdio: ["ignore", "pipe", "pipe"]
  }), /main changed/);
});

test("main PR validation recalculates the version before allowing promotion", async t => {
  const cwd = fixture(t);
  git(cwd, "update-ref", "refs/remotes/origin/main", resolve(cwd, "main"));
  write(cwd, "plugins/one/skills/example/SKILL.md", "Feature\n");
  commit(cwd, "feat(PROJ-0): add feature");
  const result = await plan(cwd);
  const head = prepareCommit(cwd, { ...result, plan: { ...result.plan, releaseVersion: "1.0.1" } });
  write(cwd, "event.json", { pull_request: { base: { ref: "main" }, head: { sha: head } } });
  assert.throws(() => execFileSync("node", [path.join(tooling, "check-pr.cjs")], {
    cwd, env: { ...process.env, GITHUB_EVENT_PATH: path.join(cwd, "event.json") }, stdio: ["ignore", "pipe", "pipe"]
  }), /semantic-release calculated 1.1.0/);
});

async function controllerFixture(t) {
  const cwd = fixture(t);
  write(cwd, "plugins/one/skills/example/SKILL.md", "Feature\n");
  commit(cwd, "feat(PROJ-0): add feature");
  const result = await plan(cwd);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "skills-release-api-test-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  const stateFile = path.join(dir, "state.json");
  const resultFile = path.join(dir, "plan.json");
  const before = git(cwd, "ls-tree", "-r", result.plan.sourceSha).split("\n").map(line => {
    const [metadata, file] = line.split("\t");
    const [mode, type, sha] = metadata.split(" ");
    return { path: file, mode, type, sha };
  });
  fs.writeFileSync(stateFile, JSON.stringify({ main: result.plan.baseSha, source: result.plan.sourceSha, before, pulls: [], calls: [], commits: 0, failPr: true, firstPrNumber: 40 }));
  fs.writeFileSync(resultFile, JSON.stringify(result));
  // Absolute interpreter/transport paths avoid shell interpretation in fixtures.
  fs.writeFileSync(path.join(dir, "gh"), `#!${process.execPath}\nrequire(${JSON.stringify(path.join(tooling, "tests/fake-gh.cjs"))});\n`);
  fs.chmodSync(path.join(dir, "gh"), 0o755);
  return {
    result,
    request: endpoint => JSON.parse(execFileSync(path.join(dir, "gh"), ["api", endpoint, "--method", "GET"], {
      encoding: "utf8", env: { ...process.env, RELEASE_TEST_STATE: stateFile }
    })),
    read: () => JSON.parse(fs.readFileSync(stateFile, "utf8")),
    update: value => fs.writeFileSync(stateFile, JSON.stringify(value)),
    select: value => fs.writeFileSync(resultFile, JSON.stringify(value)),
    advance: async (message = "fix(PROJ-0): refine feature") => {
      write(cwd, "plugins/one/skills/example/SKILL.md", `Updated feature: ${message}\n`);
      commit(cwd, message);
      const next = await plan(cwd);
      const state = JSON.parse(fs.readFileSync(stateFile, "utf8"));
      state.source = next.plan.sourceSha;
      state.before = git(cwd, "ls-tree", "-r", state.source).split("\n").map(line => {
        const [metadata, file] = line.split("\t");
        const [mode, type, sha] = metadata.split(" ");
        return { path: file, mode, type, sha };
      });
      fs.writeFileSync(stateFile, JSON.stringify(state));
      fs.writeFileSync(resultFile, JSON.stringify(next));
      return next;
    },
    run: () => execFileSync(process.execPath, [path.join(tooling, "github.mjs"), "prepare", resultFile], {
      cwd, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"],
      env: { ...process.env, PATH: `${dir}${path.delimiter}${process.env.PATH}`, GITHUB_REPOSITORY: "example/skills", GH_TOKEN: "fixture-only", RELEASE_TEST_STATE: stateFile }
    })
  };
}

test("a PR-creation retry verifies and reuses the signed candidate without another commit", async t => {
  const controller = await controllerFixture(t);
  assert.throws(controller.run, /Simulated PR creation failure/);
  assert.equal(controller.read().commits, 1);
  assert.match(controller.run(), /Created PR/);
  assert.equal(controller.read().commits, 1);
  assert.equal(controller.read().pulls.length, 1);
  const writesBefore = controller.read().calls.filter(call => call.method === "POST").length;
  assert.match(controller.run(), /Existing PR/);
  assert.equal(controller.read().calls.filter(call => call.method === "POST").length, writesBefore);
});

async function openCandidate(t) {
  const controller = await controllerFixture(t);
  controller.update({ ...controller.read(), failPr: false });
  controller.run();
  return controller;
}

test("unreadable candidate plans identify the PR and fail before any writes", async t => {
  for (const response of [
    { encoding: "none", content: "" },
    { encoding: "none", content: null },
    { encoding: "base64", content: {} },
    null,
    { encoding: "base64", content: Buffer.from("invalid json").toString("base64") },
    { encoding: "base64", content: Buffer.from("null").toString("base64") }
  ]) {
    await t.test(JSON.stringify(response), async t => {
      const controller = await openCandidate(t);
      await controller.advance();
      const state = controller.read();
      const writes = state.calls.filter(call => call.method !== "GET").length;
      controller.update({ ...state, planResponse: response });
      assert.throws(controller.run, error => {
        assert.match(error.message, /Cannot read release plan|Invalid release plan/);
        assert.ok(error.message.includes(state.pulls[0].html_url));
        return true;
      });
      assert.equal(controller.read().calls.filter(call => call.method !== "GET").length, writes);
      assert.equal(controller.read().pulls[0].state, "open");
    });
  }
});

test("the API fixture preserves refs, commit parents, trees and blobs for superseded candidates", async t => {
  const controller = await openCandidate(t);
  const original = controller.read().pulls[0];
  await controller.advance();
  controller.run();
  for (const pr of controller.read().pulls) {
    assert.equal(controller.request(`repos/example/skills/git/ref/heads/${pr.head.ref}`).object.sha, pr.head.sha);
    const commit = controller.request(`repos/example/skills/git/commits/${pr.head.sha}`);
    const tree = controller.request(`repos/example/skills/git/trees/${commit.tree.sha}?recursive=1`).tree;
    const entry = tree.find(value => value.path === ".release-plan.json");
    const blob = controller.request(`repos/example/skills/git/blobs/${entry.sha}`);
    const plan = JSON.parse(Buffer.from(blob.content, "base64"));
    assert.equal(commit.parents[0].sha, plan.sourceSha);
    const source = controller.request(`repos/example/skills/git/trees/${plan.sourceSha}?recursive=1`).tree;
    assert.ok(source.some(value => value.path === "plugins/one/skills/example/SKILL.md"));
    if (pr.number === original.number) assert.equal(plan.sourceSha, controller.result.plan.sourceSha);
  }
});

test("new integration changes create a replacement before closing the old PR with a link", async t => {
  const controller = await openCandidate(t);
  const original = controller.read().pulls[0];
  await controller.advance("feat(PROJ-0)!: replace feature\n\nBREAKING CHANGE: change route");
  assert.match(controller.run(), /Superseded PR/);
  const state = controller.read();
  assert.equal(state.commits, 2);
  assert.equal(state.pulls.length, 2);
  assert.equal(state.pulls[0].state, "closed");
  assert.equal(state.pulls[1].state, "open");
  assert.equal(state.pulls[0].head.sha, original.head.sha);
  assert.equal(state.pulls[0].head.ref, original.head.ref);
  assert.match(state.pulls[1].head.ref, /skills-2\.0\.0-/);
  assert.ok(state.pulls[0].body.includes(state.pulls[1].html_url));
  const created = state.calls.findIndex(call => call.method === "POST" && call.endpoint.endsWith("/pulls") && call.body.head === state.pulls[1].head.ref);
  const closed = state.calls.findIndex(call => call.method === "PATCH");
  assert.ok(created >= 0 && closed > created);
  const writes = state.calls.filter(call => call.method !== "GET").length;
  assert.match(controller.run(), /Existing PR/);
  assert.equal(controller.read().calls.filter(call => call.method !== "GET").length, writes);
});

test("failed replacement creation keeps the old PR open and retry recovers the signed commit", async t => {
  const controller = await openCandidate(t);
  await controller.advance();
  controller.update({ ...controller.read(), failPr: true });
  assert.throws(controller.run, /Simulated PR creation failure/);
  let state = controller.read();
  assert.equal(state.pulls.length, 1);
  assert.equal(state.pulls[0].state, "open");
  assert.equal(state.calls.filter(call => call.method === "PATCH").length, 0);
  assert.match(controller.run(), /Superseded PR/);
  state = controller.read();
  assert.equal(state.commits, 2);
  assert.deepEqual(state.pulls.map(pr => pr.state), ["closed", "open"]);
});

test("cleanup failure reuses the replacement on retry without duplicate PRs or commits", async t => {
  const controller = await openCandidate(t);
  await controller.advance();
  controller.update({ ...controller.read(), failClose: true });
  assert.throws(controller.run, /Simulated PR closure failure/);
  assert.deepEqual(controller.read().pulls.map(pr => pr.state), ["open", "open"]);
  assert.match(controller.run(), /Existing PR[\s\S]*Superseded PR/);
  const state = controller.read();
  assert.equal(state.pulls.length, 2);
  assert.equal(state.commits, 2);
  assert.deepEqual(state.pulls.map(pr => pr.state), ["closed", "open"]);
});

test("replacement cleanup leaves fork, legacy, and unrelated PRs open", async t => {
  const controller = await openCandidate(t);
  const state = controller.read();
  const original = state.pulls[0];
  state.pulls.push(
    { ...original, number: original.number + 1, head: { ...original.head, repo: { full_name: "someone/fork" } } },
    { ...original, number: original.number + 2, head: { ...original.head, ref: "release/PROJ-0-bump-plugin-manifests-1.0.0" } },
    { ...original, number: original.number + 3, head: { ...original.head, ref: "fix/manual-release" } }
  );
  controller.update(state);
  await controller.advance();
  controller.run();
  assert.deepEqual(controller.read().pulls.map(pr => pr.state), ["closed", "open", "open", "open", "open"]);
});

test("a delayed preparation cannot replace a newer open candidate", async t => {
  const controller = await openCandidate(t);
  await controller.advance();
  controller.run();
  const before = controller.read();
  const writes = before.calls.filter(call => call.method !== "GET").length;
  controller.select(controller.result);
  assert.throws(controller.run, /newer or unrelated source history/);
  const after = controller.read();
  assert.equal(after.calls.filter(call => call.method !== "GET").length, writes);
  assert.deepEqual(after.pulls.map(pr => pr.state), ["closed", "open"]);
});

test("main advancing during replacement creation leaves old candidates open", async t => {
  const controller = await openCandidate(t);
  await controller.advance();
  controller.update({ ...controller.read(), advanceMainOnPr: true });
  assert.throws(controller.run, /main changed; existing release candidates remain open/);
  const state = controller.read();
  assert.deepEqual(state.pulls.map(pr => pr.state), ["open", "open"]);
  assert.equal(state.calls.filter(call => call.method === "PATCH").length, 0);
});

test("a candidate modified during replacement creation is left open", async t => {
  const controller = await openCandidate(t);
  await controller.advance();
  const original = controller.read().pulls[0];
  controller.update({ ...controller.read(), changePrOnRead: original.number });
  assert.throws(controller.run, /Release candidate changed/);
  assert.deepEqual(controller.read().pulls.map(pr => pr.state), ["open", "open"]);
  assert.equal(controller.read().calls.filter(call => call.method === "PATCH").length, 0);
});

test("a replacement modified before cleanup leaves old candidates open", async t => {
  const controller = await openCandidate(t);
  await controller.advance();
  controller.update({ ...controller.read(), changeCreatedPrOnRead: true });
  assert.throws(controller.run, /Replacement PR changed/);
  assert.deepEqual(controller.read().pulls.map(pr => pr.state), ["open", "open"]);
  assert.equal(controller.read().calls.filter(call => call.method === "PATCH").length, 0);
});

test("no-release and synchronization outcomes leave existing release candidates open", async t => {
  const controller = await openCandidate(t);
  controller.select({ status: "no-release" });
  assert.match(controller.run(), /No releasable skills changes/);
  controller.select({ status: "needs-sync" });
  assert.match(controller.run(), /synchronization PR/);
  const state = controller.read();
  assert.equal(state.pulls[0].state, "open");
  assert.equal(state.calls.filter(call => call.method === "PATCH").length, 0);
});

test("a retry rejects candidate changes outside the planned files", async t => {
  const controller = await controllerFixture(t);
  assert.throws(controller.run, /Simulated PR creation failure/);
  const state = controller.read();
  const candidate = state.commitsBySha[Object.values(state.refs)[0]];
  state.trees[candidate.tree.sha].push({ path: "unreviewed.sh", type: "blob", mode: "100755", sha: "a".repeat(40) });
  controller.update(state);
  assert.throws(controller.run, /Unexpected candidate change/);
  assert.equal(controller.read().pulls.length, 0);
});

test("main advancing after preview blocks branch creation", async t => {
  const controller = await controllerFixture(t);
  const state = controller.read();
  state.main = "b".repeat(40);
  controller.update(state);
  assert.throws(controller.run, /main changed during preparation/);
  assert.equal(controller.read().calls.filter(call => call.method === "POST").length, 0);
});
