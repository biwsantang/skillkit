const { pathToFileURL } = require("node:url");
const { skillsCommits } = require("./git.cjs");

exports.generateNotes = async (options, context) => {
  const plugin = require.resolve(options.jiraHost ? "semantic-release-jira-notes" : "@semantic-release/release-notes-generator", { paths: [process.env.SEMREL_DIR || __dirname] });
  const { generateNotes } = await import(pathToFileURL(plugin).href);
  return generateNotes(options, { ...context, commits: skillsCommits(context.cwd, context.commits) });
};
