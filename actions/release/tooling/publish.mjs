import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { planRelease } from './prepare.mjs';
import { assertPrepared } from './git.cjs';

// The injected publisher is used by isolated tests; production always loads the
// pinned action-owned semantic-release package. Verification precedes invocation.
export async function publishPrepared(cwd, config, env, publisher) {
  const result = await planRelease(cwd, 'HEAD', 'HEAD');
  if (result.status === 'no-release') return false;
  if (result.status !== 'ready') throw new Error(`Unexpected publication state: ${result.status}`);
  assertPrepared(cwd, 'HEAD', { releaseVersion: result.plan.releaseVersion, previousTag: result.plan.previousTag });
  const actionRoot = fileURLToPath(new URL('..', import.meta.url));
  publisher ||= (await import('../publisher/node_modules/semantic-release/index.js')).default;
  const released = await publisher({
    branches: [config.releaseBranch], tagFormat: 'v${version}',
    plugins: [
      path.join(actionRoot, 'tooling/semantic-plugin.cjs'),
      [path.join(actionRoot, 'tooling/notes-plugin.cjs'), config.notes],
      ['@semantic-release/github', { successComment: false, failComment: false, labels: false, releasedLabels: false, failTitle: false, draftRelease: false }]
    ],
    extends: [], dryRun: false
  }, { cwd, env: { ...env, SEMREL_DIR: path.join(actionRoot, 'publisher') } });
  if (!released || released.nextRelease.version !== result.plan.releaseVersion) throw new Error('Publisher disagreed with the verified candidate');
  return released;
}
