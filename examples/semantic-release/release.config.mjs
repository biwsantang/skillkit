// Release a marketplace with semantic-release and existing plugins. Copy this file and
// package.json to the repository root. See docs/releasing-with-semantic-release.md.
//
// One version for the whole marketplace, tagged vX.Y.Z. Replace the plugin paths.
const manifests = [
  'plugins/example/.claude-plugin/plugin.json',
  'plugins/example/.codex-plugin/plugin.json'
];

export default {
  branches: ['main'],
  tagFormat: 'v${version}',
  plugins: [
    ['@semantic-release/commit-analyzer', { preset: 'conventionalcommits' }],
    ['@semantic-release/release-notes-generator', { preset: 'conventionalcommits' }],
    // Check the manifests agree, then write the next version into them.
    ['@biwsantang/semantic-release-skills-plugins', { manifests }],
    // Commit the stamped files. The release branch must accept a push from the release
    // token; see the protected-branch notes in the guide.
    ['@semantic-release/git', { assets: manifests, message: 'chore(release): ${nextRelease.version} [skip ci]' }],
    ['@semantic-release/github', {
      successCommentCondition: false,
      failCommentCondition: false,
      labels: false,
      releasedLabels: false
    }],
    // Moves the plain v<major> tag to the new release.
    'semantic-release-major-tag'
  ]
};
