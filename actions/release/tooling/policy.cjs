// One policy for the promotion preview and the shared semantic-release worker.
module.exports = {
  analyzer: {
    preset: "conventionalcommits",
    releaseRules: [
      { breaking: true, release: "major" },
      { revert: true, release: "patch" },
      ...["fix", "perf", "style", "chore", "docs", "test", "ci"].map(type => ({ type, release: "patch" })),
      { type: "feat", release: "minor" },
      { type: "refactor", release: false },
      { type: "release", release: false }
    ]
  }
};
