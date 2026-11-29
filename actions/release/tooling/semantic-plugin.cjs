const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { skillsCommits, assertPrepared } = require("./git.cjs");
const { configuration } = require("./config.cjs");
const policy = require("./policy.cjs");

exports.analyzeCommits = async (_, context) => {
  // The pinned shared worker installs plugins in its isolated SEMREL_DIR.
  // Local preparation/tests resolve the same pinned analyzer from this directory.
  const analyzer = require.resolve("@semantic-release/commit-analyzer", { paths: [process.env.SEMREL_DIR || __dirname] });
  const { analyzeCommits } = await import(pathToFileURL(analyzer).href);
  return analyzeCommits(configuration(context.cwd).analyzer || policy.analyzer, {
    ...context, commits: skillsCommits(context.cwd, context.commits)
  });
};

exports.verifyRelease = async (_, context) => {
  assertPrepared(context.cwd, "HEAD", { releaseVersion: context.nextRelease.version, previousTag: context.lastRelease.gitTag });
};
