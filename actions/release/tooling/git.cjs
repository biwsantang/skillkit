const { configuration } = require("./config.cjs");
const { execFileSync } = require("node:child_process");

function git(cwd, ...args) {
  return execFileSync("git", args, { cwd, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
}

function resolve(cwd, ref) {
  if (!/^[a-zA-Z0-9_./-]+$/.test(ref) || ref.startsWith("-")) throw new Error("Invalid Git reference");
  return git(cwd, "rev-parse", "--verify", `${ref}^{commit}`);
}

function ancestor(cwd, base, head) {
  try { git(cwd, "merge-base", "--is-ancestor", base, head); return true; }
  catch (error) { if (error.status === 1) return false; throw error; }
}

function readJson(cwd, ref, file) {
  return JSON.parse(git(cwd, "show", `${ref}:${file}`));
}

function changedFiles(cwd, base, head) {
  return git(cwd, "diff", "--no-renames", "--name-only", base, head, "--").split("\n").filter(Boolean);
}

function stable(value) {
  if (Array.isArray(value)) return value.map(stable);
  if (value && typeof value === "object") return Object.fromEntries(Object.keys(value).sort().map(key => [key, stable(value[key])]));
  return value;
}

function manifestContent(cwd, ref, file) {
  try { const value = readJson(cwd, ref, file); delete value.version; return JSON.stringify(stable(value)); }
  catch (error) {
    // Only a missing path is absence; malformed JSON must fail closed.
    if (error.status === 128 && /does not exist|exists on disk, but not in/.test(error.stderr?.toString() ?? "")) return null;
    throw error;
  }
}

function changedPlugins(cwd, base, head) {
  const directory = configuration(cwd).pluginDirectory;
  const names = new Set();
  for (const file of changedFiles(cwd, base, head)) {
    const match = file.startsWith(`${directory}/`) ? [file, file.split("/")[1]] : null;
    if (!match) continue;
    if (/\/\.(codex|claude)-plugin\/plugin\.json$/.test(file) && manifestContent(cwd, base, file) === manifestContent(cwd, head, file)) continue;
    names.add(match[1]);
  }
  const existing = new Set(git(cwd, "ls-tree", "--name-only", `${head}:${directory}`).split("\n"));
  return [...names].filter(name => existing.has(name)).sort();
}

function isSkillsPath(file, cwd = process.cwd()) {
  return Boolean(file) && !configuration(cwd).excludedPaths.some(excluded => excluded.endsWith("/") ? file.startsWith(excluded) : file === excluded);
}

function skillsCommits(cwd, commits) {
  return commits.filter(commit => {
    const files = git(cwd, "diff-tree", "--root", "--no-commit-id", "--no-renames", "--name-only", "-r", commit.hash, "--").split("\n");
    return files.some(file => isSkillsPath(file, cwd) && file !== ".release-plan.json");
  });
}

function commitsSince(cwd, base, head) {
  const raw = git(cwd, "log", "--no-merges", "--format=%H%x00%B%x00", `${base}..${head}`);
  if (!raw) return [];
  const fields = raw.split("\0");
  const commits = [];
  for (let index = 0; index + 1 < fields.length; index += 2) commits.push({ hash: fields[index].trim(), message: fields[index + 1].trim() });
  return skillsCommits(cwd, commits);
}

function assertPrepared(cwd, head, { releaseVersion, previousTag } = {}) {
  const plan = readJson(cwd, head, ".release-plan.json");
  if (plan.schemaVersion !== 1 || !/^\d+\.\d+\.\d+$/.test(plan.releaseVersion) ||
      !/^v\d+\.\d+\.\d+$/.test(plan.previousTag) ||
      ![plan.sourceSha, plan.baseSha].every(sha => /^[0-9a-f]{40}$/.test(sha))) throw new Error("Invalid release plan");
  if (releaseVersion && plan.releaseVersion !== releaseVersion) throw new Error(`Prepared ${plan.releaseVersion}, semantic-release calculated ${releaseVersion}; prepare a new release PR`);
  if (previousTag && plan.previousTag !== previousTag) throw new Error("Release baseline changed; prepare a new release PR");
  const source = resolve(cwd, plan.sourceSha);
  const base = resolve(cwd, plan.baseSha);
  if (!ancestor(cwd, base, source) || !ancestor(cwd, source, head)) throw new Error("Release PR must preserve main/develop ancestry; use a merge commit");
  const tag = resolve(cwd, plan.previousTag);
  if (!ancestor(cwd, tag, base)) throw new Error("Previous release is not an ancestor of the promotion baseline");
  const expected = changedPlugins(cwd, tag, source);
  if (JSON.stringify(expected) !== JSON.stringify(plan.changedPlugins)) throw new Error("Changed-plugin inventory does not match the source snapshot");
  const allowed = new Set([".release-plan.json"]);
  for (const name of expected) {
    for (const kind of [".codex-plugin", ".claude-plugin"]) {
      const file = `${configuration(cwd).pluginDirectory}/${name}/${kind}/plugin.json`;
      const value = readJson(cwd, head, file);
      if (value.version !== plan.releaseVersion) throw new Error(`${file} must declare ${plan.releaseVersion}`);
      if (manifestContent(cwd, source, file) !== manifestContent(cwd, head, file)) throw new Error(`Release preparation changed manifest content: ${file}`);
      allowed.add(file);
    }
  }
  for (const file of changedFiles(cwd, source, head)) {
    if (!allowed.has(file)) throw new Error(`Release differs from the reviewed source snapshot: ${file}`);
  }
  return plan;
}

module.exports = { git, resolve, ancestor, readJson, changedFiles, changedPlugins, isSkillsPath, skillsCommits, commitsSince, assertPrepared };
