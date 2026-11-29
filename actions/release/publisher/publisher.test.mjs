import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

// Load actual installed packages without creating a Git tag or calling GitHub.
test('pinned GitHub publisher loads and excludes the unused bundled npm CLI', async () => {
  const { default: semanticRelease } = await import('semantic-release');
  const github = await import('@semantic-release/github');
  assert.equal(typeof semanticRelease, 'function');
  assert.equal(typeof github.publish, 'function');
  const lock = JSON.parse(fs.readFileSync(new URL('./package-lock.json', import.meta.url)));
  const packages = Object.keys(lock.packages);
  assert.equal(packages.some(key => key.endsWith('node_modules/npm')), false);
  assert.equal(packages.some(key => key.includes('node_modules/npm/node_modules/')), false);
  assert.equal(fs.existsSync(new URL('./node_modules/npm', import.meta.url)), false);
});

test('an accidentally enabled npm publisher rejects every supported lifecycle', async () => {
  const adapter = await import('@semantic-release/npm');
  for (const stage of ['verifyConditions', 'prepare', 'publish', 'addChannel']) {
    assert.throws(() => adapter[stage]({}, {}), /GitHub releases only; npm publication is disabled/);
  }
});
