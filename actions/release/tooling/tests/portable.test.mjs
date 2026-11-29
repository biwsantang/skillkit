import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { planRelease } from '../prepare.mjs';
import { configuration } from '../config.cjs';
import { git, resolve, assertPrepared } from '../git.cjs';
const actionRoot = fileURLToPath(new URL('../..', import.meta.url));
function fixture(t, policy = {}) {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'other-marketplace-'));
  t.after(() => fs.rmSync(cwd, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  git(cwd, 'init', '-b', 'trunk');
  git(cwd, 'config', 'user.name', 'Fixture'); git(cwd, 'config', 'user.email', 'fixture@example.invalid'); git(cwd, 'config', 'commit.gpgsign', 'false');
  git(cwd, 'remote', 'add', 'origin', 'https://github.com/example/other-marketplace.git');
  const write = (file, content) => { fs.mkdirSync(path.dirname(path.join(cwd, file)), { recursive: true }); fs.writeFileSync(path.join(cwd, file), typeof content === 'string' ? content : JSON.stringify(content)); };
  write('.marketplace-release.json', { flow: 'candidate-pr', releaseBranch: 'trunk', integrationBranch: 'next', pluginDirectory: 'bundles', excludedPaths: ['website/'], ...policy });
  for (const kind of ['.codex-plugin', '.claude-plugin']) write(`bundles/example/${kind}/plugin.json`, { name: 'example', version: '1.0.0', skills: './skills/' });
  write('bundles/example/skills/example/SKILL.md', 'Original skill');
  git(cwd, 'add', '.'); git(cwd, 'commit', '-m', 'feat: initial'); git(cwd, 'tag', 'v1.0.0');
  git(cwd, 'update-ref', 'refs/remotes/origin/trunk', resolve(cwd, 'HEAD')); git(cwd, 'switch', '-c', 'next');
  const commit = message => { git(cwd, 'add', '.'); git(cwd, 'commit', '-m', message); git(cwd, 'update-ref', 'refs/remotes/origin/next', resolve(cwd, 'HEAD')); };
  return { cwd, write, commit };
}
function run(cwd, operation, extra = {}) {
  return execFileSync(process.execPath, [path.join(actionRoot, 'run.mjs')], { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, MARKETPLACE_RELEASE_CONFIG: '', MARKETPLACE_ROOT: cwd, MARKETPLACE_OPERATION: operation, ...extra } });
}
test('external consumer needs no local scripts or releaserc; custom branches, folder and non-Jira notes work', async t => {
  const { cwd, write, commit } = fixture(t);
  write('website/page.html', 'web'); commit('fix: website change');
  assert.equal((await planRelease(cwd)).status, 'no-release');
  write('bundles/example/skills/example/SKILL.md', 'New capability'); commit('feat: portable capability');
  const result = await planRelease(cwd);
  assert.deepEqual(result.plan.changedPlugins, ['example']); assert.equal(result.plan.releaseVersion, '1.1.0');
  assert.match(result.notes, /portable capability/); assert.doesNotMatch(result.notes, /website change|atlassian/);
  const outputs = path.join(cwd, 'outputs'); run(cwd, 'preview', { GITHUB_OUTPUT: outputs });
  const report = fs.readFileSync(outputs, 'utf8'); assert.match(report, /release-status=ready/); assert.match(report, /release-version=1.1.0/);
  fs.rmSync(outputs);
  const preview = report.match(/release-plan-file=(.+)/)[1]; t.after(() => fs.rmSync(path.dirname(preview), { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  assert.equal(JSON.parse(fs.readFileSync(preview)).plan.sourceSha, resolve(cwd, 'HEAD'));
  write('.release-plan.json', result.plan);
  for (const kind of ['.codex-plugin', '.claude-plugin']) write(`bundles/example/${kind}/plugin.json`, { name: 'example', version: '1.1.0', skills: './skills/' });
  commit('release: prepare'); assertPrepared(cwd, 'HEAD');
  write('event.json', { pull_request: { base: { ref: 'trunk' }, head: { sha: resolve(cwd, 'HEAD') } } });
  assert.match(run(cwd, 'verify-pr', { GITHUB_EVENT_PATH: path.join(cwd, 'event.json') }), /verified/);
});
test('portable action refuses missing write credentials and unknown operations before mutation', t => {
  const { cwd } = fixture(t);
  for (const operation of ['prepare', 'sync', 'publish']) assert.throws(() => run(cwd, operation, { MARKETPLACE_GITHUB_TOKEN: '' }), /github-token is required/);
  assert.throws(() => run(cwd, 'auto-merge'), /Unknown marketplace operation/);
});
test('a trunk repository previews from its own tag and refuses promotion operations', t => {
  const { cwd, write, commit } = fixture(t, { flow: 'trunk', integrationBranch: undefined });
  write('bundles/example/skills/example/SKILL.md', 'Trunk capability'); commit('feat: trunk capability');
  const outputs = path.join(cwd, 'outputs'); run(cwd, 'preview', { GITHUB_OUTPUT: outputs });
  const report = fs.readFileSync(outputs, 'utf8'); assert.match(report, /release-status=ready/); assert.match(report, /release-version=1.1.0/);
  const file = report.match(/release-plan-file=(.+)/)[1]; t.after(() => fs.rmSync(path.dirname(file), { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  const result = JSON.parse(fs.readFileSync(file, 'utf8'));
  assert.equal(result.flow, 'trunk'); assert.equal(result.plan.releaseVersion, '1.1.0'); assert.deepEqual(result.plan.changedPlugins, ['example']);
  for (const operation of ['prepare', 'verify-pr', 'verify-main', 'sync', 'publish']) {
    assert.throws(() => run(cwd, operation, { MARKETPLACE_GITHUB_TOKEN: 'unused' }), /not available for flow "trunk"/);
  }
});
test('unsafe or misspelled configuration fails rather than silently releasing from default branches', t => {
  const { cwd, write } = fixture(t);
  for (const value of [{ releaseBranch: '-main' }, { pluginDirectory: '../outside' }, { commitPrefix: 'feat' }, { releaseBrnch: 'trunk' }, { excludedPaths: ['../outside/'] }]) {
    write('.marketplace-release.json', value); assert.throws(() => configuration(cwd), /Invalid|must|Unknown/);
  }
});
test('consumer-selected analyzer policy is shared by preview and verification', async t => {
  const { cwd, write, commit } = fixture(t, { analyzer: { preset: 'conventionalcommits', releaseRules: [{ type: 'docs', release: false }] } });
  write('README.md', 'Documentation'); commit('docs: clarify use'); assert.equal((await planRelease(cwd)).status, 'no-release');
});
test('external prepare opens the configured candidate and a second-day run reuses it without writes', async t => {
  const { cwd, write, commit } = fixture(t);
  write('bundles/example/skills/example/SKILL.md', 'Feature'); commit('feat: external capability');
  const result = await planRelease(cwd);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'external-api-')); t.after(() => fs.rmSync(dir, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  const before = git(cwd, 'ls-tree', '-r', result.plan.sourceSha).split('\n').map(line => { const [metadata, file] = line.split('\t'); const [mode, type, sha] = metadata.split(' '); return { path: file, mode, type, sha }; });
  const stateFile = path.join(dir, 'state.json');
  fs.writeFileSync(stateFile, JSON.stringify({ baseBranch: 'trunk', sourceBranch: 'next', main: result.plan.baseSha, source: result.plan.sourceSha, before, pulls: [], calls: [], commits: 0 }));
  fs.writeFileSync(path.join(dir, 'gh'), `#!${process.execPath}\nrequire(${JSON.stringify(path.join(actionRoot, 'tooling/tests/fake-gh.cjs'))});\n`); fs.chmodSync(path.join(dir, 'gh'), 0o755);
  const env = { MARKETPLACE_GITHUB_TOKEN: 'fixture-only', GITHUB_REPOSITORY: 'example/other-marketplace', PATH: `${dir}:${process.env.PATH}`, RELEASE_TEST_STATE: stateFile };
  assert.match(run(cwd, 'prepare', env), /Created PR/);
  let state = JSON.parse(fs.readFileSync(stateFile)); assert.equal(state.pulls[0].base, 'trunk'); assert.match(state.pulls[0].head.ref, /^release\/marketplace-/); assert.doesNotMatch(state.pulls[0].title, /[A-Z]{2,}-[0-9]+/);
  const writes = state.calls.filter(call => call.method === 'POST').length;
  assert.match(run(cwd, 'prepare', env), /Existing PR/);
  state = JSON.parse(fs.readFileSync(stateFile)); assert.equal(state.commits, 1); assert.equal(state.calls.filter(call => call.method === 'POST').length, writes);
});
test('publication verifies the prepared candidate before invoking the pinned publisher', async t => {
  const { publishPrepared } = await import('../publish.mjs');
  const { cwd, write, commit } = fixture(t);
  let calls = 0;
  const publish = async (options, context) => {
    calls++; assert.deepEqual(options.branches, ['trunk']); assert.equal(options.plugins[2][1].successComment, false);
    assert.equal(context.cwd, cwd); assert.equal(context.env.SEMREL_DIR, path.join(actionRoot, 'publisher'));
    return { nextRelease: { version: '1.1.0' } };
  };
  assert.equal(await publishPrepared(cwd, configuration(cwd), {}, publish), false); assert.equal(calls, 0);
  write('bundles/example/skills/example/SKILL.md', 'Feature'); commit('feat: publication capability');
  await assert.rejects(publishPrepared(cwd, configuration(cwd), {}, publish)); assert.equal(calls, 0);
  const result = await planRelease(cwd); write('.release-plan.json', result.plan);
  for (const kind of ['.codex-plugin', '.claude-plugin']) write(`bundles/example/${kind}/plugin.json`, { name: 'example', version: '1.1.0', skills: './skills/' });
  commit('release: prepare');
  assert.equal((await publishPrepared(cwd, configuration(cwd), {}, publish)).nextRelease.version, '1.1.0'); assert.equal(calls, 1);
  write('bundles/example/skills/example/SKILL.md', 'Unreviewed content'); commit('release: modify after preparation');
  await assert.rejects(publishPrepared(cwd, configuration(cwd), {}, publish), /reviewed source/); assert.equal(calls, 1);
});
