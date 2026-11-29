import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { configuration } from './tooling/config.cjs';
import { assertOperation } from './tooling/flows.cjs';
import { planRelease } from './tooling/prepare.mjs';

const actionRoot = path.dirname(fileURLToPath(import.meta.url));
const cwd = path.resolve(process.env.MARKETPLACE_ROOT || process.cwd());
const operation = process.env.MARKETPLACE_OPERATION;
const config = configuration(cwd);
assertOperation(config.flow, operation);
const output = (name, value) => {
  if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `${name}=${value}\n`);
};
const execute = (file, args = [], env = process.env) => execFileSync(process.execPath, [path.join(actionRoot, 'tooling', file), ...args], { cwd, env, stdio: 'inherit' });
if (['prepare', 'sync', 'publish'].includes(operation) && !process.env.MARKETPLACE_GITHUB_TOKEN) throw new Error('github-token is required for write operations');
const writeEnv = { ...process.env, GH_TOKEN: process.env.MARKETPLACE_GITHUB_TOKEN, GITHUB_TOKEN: process.env.MARKETPLACE_GITHUB_TOKEN };
if (operation === 'preview' || operation === 'prepare') {
  const result = await planRelease(cwd, undefined, process.env.MARKETPLACE_SOURCE_REFERENCE || undefined);
  const directory = fs.mkdtempSync(path.join(process.env.RUNNER_TEMP || os.tmpdir(), 'marketplace-release-'));
  const file = path.join(directory, 'release-plan.json');
  fs.writeFileSync(file, JSON.stringify(result, null, 2) + '\n', { mode: 0o600 });
  output('release-status', result.status);
  output('release-plan-file', file);
  if (result.plan) {
    output('release-version', result.plan.releaseVersion);
    output('source-revision', result.plan.sourceSha);
  }
  console.log(`Marketplace preparation: ${result.status}`);
  if (operation === 'prepare') execute('github.mjs', ['prepare', file], writeEnv);
} else if (operation === 'sync') execute('github.mjs', ['sync'], writeEnv);
else if (operation === 'verify-pr') execute('check-pr.cjs');
else if (operation === 'verify-main') execute('verify-main.mjs');
else {
  const { publishPrepared } = await import('./tooling/publish.mjs');
  const released = await publishPrepared(cwd, config, writeEnv);
  output('release-required', Boolean(released));
  if (released) output('release-version', released.nextRelease.version);
}
