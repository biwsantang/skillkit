const fs = require("node:fs");
const path = require("node:path");

const FLOWS = ["trunk", "manual", "candidate-pr"];
const CANDIDATE_ONLY = ["integrationBranch", "candidatePrefix"];

// Data-only caller policy. Never import or execute code from the integration ref.
function configuration(cwd) {
  const file = process.env.MARKETPLACE_RELEASE_CONFIG || ".marketplace-release.json";
  const location = path.resolve(cwd, file);
  const supplied = fs.existsSync(location) ? JSON.parse(fs.readFileSync(location, "utf8")) : {};
  if (process.env.MARKETPLACE_RELEASE_CONFIG && !fs.existsSync(location)) throw new Error("Release configuration does not exist");
  if (!supplied || typeof supplied !== "object" || Array.isArray(supplied)) throw new Error("Invalid release configuration");
  const known = ["flow", "releaseBranch", "integrationBranch", "pluginDirectory", "candidatePrefix", "commitPrefix", "excludedPaths", "notes", "analyzer"];
  for (const key of Object.keys(supplied)) if (!known.includes(key)) throw new Error(`Unknown release setting: ${key}`);
  const flow = supplied.flow ?? "trunk";
  if (!FLOWS.includes(flow)) throw new Error(`Invalid flow: ${flow}; use ${FLOWS.join(", ")}`);
  // The promotion settings belong to the candidate-pr flow; elsewhere they are a mistake, not a default.
  if (flow !== "candidate-pr") {
    for (const key of CANDIDATE_ONLY) if (key in supplied) throw new Error(`${key} is only valid with flow "candidate-pr"`);
  }
  const defaults = flow === "candidate-pr" ? { integrationBranch: "develop", candidatePrefix: "release/marketplace-" } : {};
  const value = {
    releaseBranch: "main", pluginDirectory: "plugins", commitPrefix: "release",
    excludedPaths: [], notes: { preset: "conventionalcommits" }, ...defaults, ...supplied, flow
  };
  for (const key of ["releaseBranch", ...(flow === "candidate-pr" ? CANDIDATE_ONLY : [])]) {
    if (typeof value[key] !== "string" || !/^[a-zA-Z0-9][a-zA-Z0-9_./-]*$/.test(value[key]) || /\.\.|\/\/|\/$/.test(value[key])) throw new Error(`Invalid ${key}`);
  }
  if (flow === "candidate-pr" && value.releaseBranch === value.integrationBranch) throw new Error("Release and integration branches must differ");
  if (typeof value.pluginDirectory !== "string" || !/^[a-zA-Z0-9_-]+$/.test(value.pluginDirectory)) throw new Error("pluginDirectory must be one repository-relative folder");
  if (!/^release(?:\([a-zA-Z0-9_-]+\))?$/.test(value.commitPrefix)) throw new Error("commitPrefix must be a conventional release commit prefix");
  if (!Array.isArray(value.excludedPaths) || value.excludedPaths.some(p => typeof p !== "string" || !p || p.startsWith("/") || p.split("/").includes(".."))) throw new Error("Invalid excludedPaths");
  if (!value.notes || typeof value.notes !== "object" || Array.isArray(value.notes)) throw new Error("Invalid notes configuration");
  if (value.analyzer && (typeof value.analyzer !== "object" || Array.isArray(value.analyzer))) throw new Error("Invalid analyzer configuration");
  return value;
}
module.exports = { configuration, FLOWS };
