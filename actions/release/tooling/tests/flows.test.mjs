import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { configuration, FLOWS } = require("../config.cjs");
const { assertOperation, OPERATIONS, ALL } = require("../flows.cjs");
const schemaFile = fileURLToPath(new URL("../../release-plan.schema.json", import.meta.url));

function configured(settings) {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), "release-flow-"));
  const previous = process.env.MARKETPLACE_RELEASE_CONFIG;
  if (settings === undefined) delete process.env.MARKETPLACE_RELEASE_CONFIG;
  else {
    fs.writeFileSync(path.join(cwd, "release.json"), JSON.stringify(settings));
    process.env.MARKETPLACE_RELEASE_CONFIG = "release.json";
  }
  try { return configuration(cwd); }
  finally {
    if (previous === undefined) delete process.env.MARKETPLACE_RELEASE_CONFIG;
    else process.env.MARKETPLACE_RELEASE_CONFIG = previous;
    fs.rmSync(cwd, { recursive: true, force: true });
  }
}

test("with no configuration the flow is trunk and carries no promotion settings", () => {
  const value = configured(undefined);
  assert.equal(value.flow, "trunk");
  assert.equal(value.releaseBranch, "main");
  assert.equal(value.integrationBranch, undefined);
  assert.equal(value.candidatePrefix, undefined);
});

test("candidate-pr keeps the promotion defaults", () => {
  const value = configured({ flow: "candidate-pr" });
  assert.equal(value.integrationBranch, "develop");
  assert.equal(value.candidatePrefix, "release/marketplace-");
});

test("candidate-pr still requires different release and integration branches", () => {
  assert.throws(() => configured({ flow: "candidate-pr", releaseBranch: "main", integrationBranch: "main" }), /must differ/);
});

test("trunk and manual may release from the integration branch name without a conflict", () => {
  for (const flow of ["trunk", "manual"]) assert.equal(configured({ flow, releaseBranch: "develop" }).releaseBranch, "develop");
});

test("promotion settings are rejected outside candidate-pr", () => {
  for (const flow of [undefined, "trunk", "manual"]) {
    assert.throws(() => configured({ flow, integrationBranch: "develop" }), /only valid with flow "candidate-pr"/);
    assert.throws(() => configured({ flow, candidatePrefix: "release/x-" }), /only valid with flow "candidate-pr"/);
  }
});

test("an unknown flow fails closed", () => {
  assert.throws(() => configured({ flow: "gitflow" }), /Invalid flow/);
});

test("only candidate-pr supports every operation; the others support preview", () => {
  assert.deepEqual(OPERATIONS["candidate-pr"], ALL);
  for (const flow of ["trunk", "manual"]) {
    assertOperation(flow, "preview");
    for (const operation of ALL.filter(name => name !== "preview")) {
      assert.throws(() => assertOperation(flow, operation), new RegExp(`not available for flow "${flow}"`));
    }
  }
  assert.deepEqual([...FLOWS].sort(), Object.keys(OPERATIONS).sort());
});

test("an unknown operation is rejected for every flow", () => {
  for (const flow of FLOWS) assert.throws(() => assertOperation(flow, "deploy"), /Unknown marketplace operation/);
});

test("the plan schema documents the fields the planner returns", () => {
  const schema = JSON.parse(fs.readFileSync(schemaFile, "utf8"));
  assert.deepEqual(schema.required, ["status", "flow"]);
  assert.deepEqual(schema.properties.status.enum, ["ready", "no-release", "needs-sync"]);
  assert.deepEqual(schema.properties.flow.enum, FLOWS);
  assert.deepEqual(schema.properties.plan.required, ["schemaVersion", "releaseVersion", "previousTag", "baseSha", "sourceSha", "changedPlugins"]);
});
