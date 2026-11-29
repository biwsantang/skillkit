import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { configuration } from "./config.cjs";
import semver from "semver";
import { generateNotes } from "./notes-plugin.cjs";
import { analyzeCommits } from "./semantic-plugin.cjs";
import { git, resolve, ancestor, commitsSince, changedPlugins, readJson } from "./git.cjs";

export async function planRelease(cwd, baseRef, sourceRef) {
  const config = configuration(cwd);
  // Promotion compares the release branch with the integration branch. The other flows plan
  // the next release from the last stable tag to the checked-out commit.
  const promotion = config.flow === "candidate-pr";
  baseRef ||= promotion ? `origin/${config.releaseBranch}` : "HEAD";
  sourceRef ||= promotion ? `origin/${config.integrationBranch}` : "HEAD";
  const baseSha = resolve(cwd, baseRef);
  const sourceSha = resolve(cwd, sourceRef);
  if (!ancestor(cwd, baseSha, sourceSha)) return { status: "needs-sync", flow: config.flow, baseSha, sourceSha };
  const tags = git(cwd, "tag", "--merged", baseSha).split("\n").filter(tag => /^v\d+\.\d+\.\d+$/.test(tag));
  tags.sort((left, right) => semver.rcompare(left.slice(1), right.slice(1)));
  const previousTag = tags[0];
  if (!previousTag) throw new Error("No stable release tag on main; establish the initial baseline explicitly");
  const lastSha = resolve(cwd, previousTag);
  const commits = commitsSince(cwd, lastSha, sourceSha);
  const logger = { log() {}, error() {} };
  const releaseType = await analyzeCommits({}, { cwd, commits, logger });
  if (!releaseType) return { status: "no-release", flow: config.flow, baseSha, sourceSha, previousTag };
  const releaseVersion = semver.inc(previousTag.slice(1), releaseType);
  const plugins = changedPlugins(cwd, lastSha, sourceSha);
  for (const name of plugins) {
    const versions = [".codex-plugin", ".claude-plugin"].map(kind => readJson(cwd, sourceSha, `${config.pluginDirectory}/${name}/${kind}/plugin.json`).version);
    if (versions[0] !== versions[1] || versions.some(version => !semver.valid(version) || semver.gt(version, releaseVersion))) {
      throw new Error(`Invalid or newer manifest versions in ${name}; cannot prepare ${releaseVersion}`);
    }
  }
  const notesConfig = config.notes;
  const notes = await generateNotes(notesConfig, {
    cwd, commits, logger,
    options: { repositoryUrl: git(cwd, "remote", "get-url", "origin") },
    lastRelease: { version: previousTag.slice(1), gitTag: previousTag, gitHead: lastSha },
    nextRelease: { version: releaseVersion, gitTag: `v${releaseVersion}`, gitHead: sourceSha }
  });
  return {
    status: "ready", flow: config.flow, notes,
    plan: { schemaVersion: 1, releaseVersion, previousTag, baseSha, sourceSha, changedPlugins: plugins }
  };
}

export async function runPreview() {
  const output = process.argv[2];
  if (!output) throw new Error("Usage: node scripts/release/prepare.mjs <output.json> [source-ref]");
  const result = await planRelease(process.cwd(), undefined, process.argv[3]);
  fs.writeFileSync(output, JSON.stringify(result, null, 2) + "\n");
  if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `release-status=${result.status}\n`);
  console.log(`Release preparation: ${result.status}`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await runPreview();
