import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync, spawnSync } from 'node:child_process';
const actionRoot = fileURLToPath(new URL('..', import.meta.url));
function fixture(t) {
  const cwd = fs.mkdtempSync(path.join(os.tmpdir(), 'marketplace-validation-'));
  t.after(() => fs.rmSync(cwd, { recursive: true, force: true, maxRetries: 3, retryDelay: 100 }));
  const write = (file, value) => { fs.mkdirSync(path.dirname(path.join(cwd, file)), { recursive: true }); fs.writeFileSync(path.join(cwd, file), typeof value === 'string' ? value : JSON.stringify(value)); };
  execFileSync('git', ['init'], { cwd, stdio: 'pipe' });
  for (const kind of ['.codex-plugin', '.claude-plugin']) write(`bundles/example/${kind}/plugin.json`, { name: 'example', version: '1.0.0', skills: './skills/' });
  write('bundles/example/skills/reference/SKILL.md', '---\nname: reference\ndescription: A portable reference skill.\n---\nUse this reference.\n');
  write('.agents/plugins/marketplace.json', { plugins: [{ name: 'example', source: { path: './bundles/example' } }] });
  write('.claude-plugin/marketplace.json', { plugins: [{ name: 'example', source: './bundles/example' }] });
  execFileSync('git', ['add', '.'], { cwd });
  const run = extra => { try { return execFileSync('python3', ['-m', 'skillkit', 'marketplace'], { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, PYTHONPATH: path.join(actionRoot, 'src'), MARKETPLACE_ROOT: cwd, MARKETPLACE_PLUGIN_DIRECTORY: 'bundles', MARKETPLACE_VALIDATION_POLICY: path.join(actionRoot, 'src', 'skillkit', 'data', 'presets', 'default.json'), ...extra } }); } catch (error) { error.message += '\n' + error.stdout + '\n' + error.stderr; throw error; } };
  return { cwd, write, run };
}
test('external marketplace uses default policy without organisation-specific conventions or maintainer files', t => {
  const { run } = fixture(t); assert.match(run(), /Passed: 1/);
});
test('mismatched versions and catalogue paths fail the external consumer gate', t => {
  const { write, run } = fixture(t);
  write('bundles/example/.claude-plugin/plugin.json', { name: 'example', version: '1.0.1', skills: './skills/' });
  assert.throws(() => run(), /versions must match/);
  write('bundles/example/.claude-plugin/plugin.json', { name: 'example', version: '1.0.0', skills: './skills/' });
  write('.agents/plugins/marketplace.json', { plugins: [{ name: 'example', source: { path: './wrong/example' } }] });
  assert.throws(() => run(), /source path mismatch/);
});
test('opt-in maintainer policy and malformed policy fail closed', t => {
  const { cwd, write, run } = fixture(t);
  write('policy.json', { 'require-maintainer-guides': true });
  assert.throws(() => run({ MARKETPLACE_VALIDATION_POLICY: path.join(cwd, 'policy.json') }), /Missing.*maintainer/);
  write('policy.json', { 'require-maintainer-guides': 'false' });
  assert.throws(() => run({ MARKETPLACE_VALIDATION_POLICY: path.join(cwd, 'policy.json') }), /must be boolean/);
});

test('policy extends the default preset for both shell and native validators', t => {
  const { cwd, write, run } = fixture(t);
  const env = { MARKETPLACE_VALIDATION_POLICY: path.join(cwd, 'policy.json'), PYTHONPATH: path.join(actionRoot, 'src') };
  const native = () => spawnSync('python3', ['-c', 'import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps([e["rule"] for e in r["errors"]]))'], { cwd, env: { ...process.env, MARKETPLACE_ROOT: cwd, MARKETPLACE_PLUGIN_DIRECTORY: 'bundles', ...env }, encoding: 'utf8' });
  write('policy.json', { extends: 'default', 'enforce-action-names': true });
  assert.throws(() => run(env), /naming policy/);
  assert.match(native().stdout, /skill-action-name/);
  write('policy.json', { extends: 'default', 'enforce-action-names': true, 'skill-name-exceptions': ['reference'] });
  assert.match(run(env), /Passed: 1/);
  assert.equal(native().stdout.trim(), '[]');
  write('policy.json', { extends: '../outside.json' });
  assert.throws(() => run(env), /repository-relative/);
});

test('size recommendation counts the parsed full description, including folded YAML', t => {
  const { write, run } = fixture(t);
  write('bundles/example/skills/reference/SKILL.md', `---\nname: reference\ndescription: >-\n  ${'a'.repeat(430)}\n---\nBody.\n`);
  const output = run();
  assert.match(output, /Metadata 109, body 1; UTF-8 bytes \/ 4/);
});

test('size estimate includes horizontal rules in the Markdown body', t => {
  const { write, run } = fixture(t);
  write('bundles/example/skills/reference/SKILL.md', `---\nname: reference\ndescription: Simple\n---\n${'a'.repeat(20000)}\n---\n`);
  assert.match(run(), /Metadata 3, body 5001; UTF-8 bytes \/ 4/);
});

test('Offline link checker rejects a non-marketplace root', t => {
  const { cwd } = fixture(t);
  assert.throws(() => execFileSync('python3', [path.join(actionRoot, 'src', 'skillkit', 'links.py'), cwd], { encoding: 'utf8', stdio: 'pipe' }), /plugins directory/);
});


test('Offline link checker scans runtime references and reports missing files', t => {
  const { cwd, write } = fixture(t);
  write('bundles/example/skills/reference/SKILL.md', '[missing](references/missing.md)\n');
  write('bundles/example/skills/reference/maintainer/private.md', '[ignored](missing.md)\n');
  fs.renameSync(path.join(cwd, 'bundles'), path.join(cwd, 'plugins'));
  const result = spawnSync('python3', [path.join(actionRoot, 'src', 'skillkit', 'links.py'), cwd], { encoding: 'utf8' });
  assert.equal(result.status, 2);
  const report = JSON.parse(result.stdout);
  assert.equal(report.errors, 1);
  assert.ok(!Object.keys(report.error_map).some(name => name.includes('maintainer/private.md')));
});

test('Offline link checker limits scans to the selected skill or plugin', t => {
  const { cwd, write } = fixture(t);
  write('bundles/example/skills/second/SKILL.md', '[missing](gone.md)\n');
  write('bundles/other/skills/third/SKILL.md', '[missing](gone.md)\n');
  fs.renameSync(path.join(cwd, 'bundles'), path.join(cwd, 'plugins'));
  const run = target => spawnSync('python3', [path.join(actionRoot, 'src', 'skillkit', 'links.py'), cwd, '--target', target], { encoding: 'utf8' });
  assert.equal(JSON.parse(run('plugins/example/skills/reference').stdout).errors, 0);
  const result = JSON.parse(run('plugins/example').stdout);
  assert.equal(result.errors, 1);
  assert.ok(Object.keys(result.error_map).some(name => name.includes('/second/')));
  assert.equal(run('../outside').status, 1);
});

test('targeted validation reuses manifest and skill policy rules', t => {
  const { write, run } = fixture(t);
  const target = { MARKETPLACE_TARGET: 'bundles/example/skills/reference' };
  assert.match(run(target), /Passed: 1/);
  write('bundles/example/.claude-plugin/plugin.json', { name: 'example', version: '2.0.0', skills: './skills/' });
  assert.throws(() => run(target), /versions must match/);
  write('bundles/example/.claude-plugin/plugin.json', { name: 'example', version: '1.0.0', skills: './skills/' });
  write('bundles/example/skills/reference/SKILL.md', '---\nname: wrong\ndescription: sample\n---\nBody\n');
  assert.throws(() => run(target), /must match skill name/);
  assert.throws(() => run({ MARKETPLACE_TARGET: '../example' }), /Invalid marketplace target/);
});

test('shared package marketplace entry preserves portable validation and failures', t => {
  const { cwd, write, run } = fixture(t);
  const env = { ...process.env, MARKETPLACE_ROOT: cwd, MARKETPLACE_PLUGIN_DIRECTORY: 'bundles', MARKETPLACE_VALIDATION_POLICY: path.join(actionRoot, 'src', 'skillkit', 'data', 'presets', 'default.json'), PYTHONPATH: path.join(actionRoot, 'src') };
  const command = () => spawnSync('python3', ['-m', 'skillkit', 'marketplace'], { cwd, env, encoding: 'utf8' });
  assert.match(run(), /Passed: 1/);
  assert.equal(command().status, 0);
  write('bundles/example/.claude-plugin/plugin.json', { name: 'example', version: '2.0.0', skills: './skills/' });
  assert.throws(() => run(), /versions must match/);
  const result = command();
  assert.notEqual(result.status, 0);
  assert.match(result.stdout, /versions must match/);
});

test('shared rule results are stable for portable marketplace fixtures', t => {
  const { cwd, write } = fixture(t);
  const report = path.join(cwd, 'result.json');
  const env = { ...process.env, MARKETPLACE_ROOT: cwd, MARKETPLACE_PLUGIN_DIRECTORY: 'bundles', MARKETPLACE_VALIDATION_POLICY: path.join(actionRoot, 'src', 'skillkit', 'data', 'presets', 'default.json'), MARKETPLACE_REPORT: report, PYTHONPATH: path.join(actionRoot, 'src') };
  const shared = () => spawnSync('python3', ['-m', 'skillkit', 'marketplace'], { cwd, env, encoding: 'utf8' });
  const compare = expected => {
    const result = shared();
    assert.equal(result.status === 0, expected === 'PASS');
    const data = JSON.parse(fs.readFileSync(report, 'utf8'));
    const specification = data.checks.find(c => c.name === 'specification');
    assert.equal(specification.status, expected);
    assert.equal(data.checks.find(c => c.name === 'behavior').status, 'NOT_RUN');
  };
  compare('PASS');
  write('bundles/example/.codex-plugin/plugin.json', { name: 'wrong', version: '1.0.0', skills: './skills/' });
  compare('FAIL');
  write('bundles/example/.codex-plugin/plugin.json', { name: 'example', version: '1.0.0', skills: './skills/' });
  write('.claude-plugin/marketplace.json', { plugins: [{ name: 'example', source: './wrong' }] });
  compare('FAIL');
});

test('allowed-tools warns by default and can be enforced by policy', t => {
  const { write, run, cwd } = fixture(t);
  write('bundles/example/skills/reference/SKILL.md', '---\nname: reference\ndescription: test\nallowed-tools: Bash(git:*) Read\n---\nBody.\n');
  assert.match(run(), /Review allowed-tools grants/);
  write('policy.json', { rules: { 'allowed-tools': 'error' } });
  assert.throws(() => run({ MARKETPLACE_VALIDATION_POLICY: path.join(cwd, 'policy.json') }), /Review allowed-tools grants/);
});

test('rules fail each isolated mutation', async t => {
  const cases = [
    ['manifest name', f => f.write('bundles/example/.codex-plugin/plugin.json', {name:'wrong',version:'1.0.0',skills:'./skills/'})],
    ['manifest version', f => f.write('bundles/example/.codex-plugin/plugin.json', {name:'example',version:'v1.0.0',skills:'./skills/'})],
    ['manifest skills path', f => f.write('bundles/example/.codex-plugin/plugin.json', {name:'example',version:'1.0.0',skills:'skills'})],
    ['version parity', f => f.write('bundles/example/.claude-plugin/plugin.json', {name:'example',version:'2.0.0',skills:'./skills/'})],
    ['codex catalog path', f => f.write('.agents/plugins/marketplace.json',{plugins:[{name:'example',source:{path:'wrong'}}]})],
    ['claude catalog path', f => f.write('.claude-plugin/marketplace.json',{plugins:[{name:'example',source:'wrong'}]})],
    ['skill name', f => f.write('bundles/example/skills/reference/SKILL.md','---\nname: wrong\ndescription: test\n---\nBody.\n')],
    ['external runtime link', f => f.write('bundles/example/skills/reference/SKILL.md','---\nname: reference\ndescription: test\n---\n[bad](../outside)\n')],
    ['missing skills directory', f => fs.renameSync(path.join(f.cwd,'bundles/example/skills'),path.join(f.cwd,'bundles/example/not-skills'))],
    ['root skills directory', f => fs.mkdirSync(path.join(f.cwd,'skills'))],
    ['invalid policy', f => f.write('policy.json',{'enforce-action-names':'true'})],
    ['action naming policy', f => f.write('policy.json',{'enforce-action-names':true,'skill-action-prefixes':['create']})],
    ['repeated plugin namespace', f => {fs.renameSync(path.join(f.cwd,'bundles/example/skills/reference'),path.join(f.cwd,'bundles/example/skills/example')); f.write('bundles/example/skills/example/SKILL.md','---\nname: example\ndescription: test\n---\nBody\n');}],
    ['missing manifest', f => fs.unlinkSync(path.join(f.cwd,'bundles/example/.codex-plugin/plugin.json'))],
    ['invalid manifest JSON', f => f.write('bundles/example/.codex-plugin/plugin.json','{')],
    ['duplicate catalog entry', f => f.write('.claude-plugin/marketplace.json',{plugins:[{name:'example',source:'./bundles/example'},{name:'example',source:'./bundles/example'}]})],
    ['required maintainer guide', f => f.write('policy.json',{'require-maintainer-guides':true})],
    ['unreferenced hook', f => {f.write('policy.json',{'validate-python-hooks':true}); f.write('bundles/example/hooks/orphan.py','print(1)\n');}],
    ['duplicate skill names', f => {
      for (const kind of ['.codex-plugin','.claude-plugin']) f.write(`bundles/second/${kind}/plugin.json`,{name:'second',version:'1.0.0',skills:'./skills/'});
      f.write('bundles/second/skills/reference/SKILL.md','---\nname: reference\ndescription: test\n---\nBody\n');
      f.write('.agents/plugins/marketplace.json',{plugins:[{name:'example',source:{path:'./bundles/example'}},{name:'second',source:{path:'./bundles/second'}}]});
      f.write('.claude-plugin/marketplace.json',{plugins:[{name:'example',source:'./bundles/example'},{name:'second',source:'./bundles/second'}]});
      execFileSync('git',['add','.'],{cwd:f.cwd});
    }],
    ['retired id', f => {f.write('policy.json',{'retired-skill-ids':['old-skill'],'reference-scan-paths':['README.md']}); f.write('README.md','/skills/old-skill\n');}],
    ['retired route', f => {f.write('policy.json',{'retired-skill-routes':['example:old-skill'],'reference-scan-paths':['README.md']}); f.write('README.md','example:old-skill\n');}],
  ];
  for (const [name, mutate] of cases) await t.test(name, st => {
    const f = fixture(st);
    const policyPath = path.join(f.cwd,'policy.json');
    f.write('policy.json', {});
    mutate(f);
    const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:policyPath, PYTHONPATH:actionRoot};
    const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
    assert.equal(native.status, 1, `fixture did not fail: ${native.stdout} ${native.stderr}`);
      });
});

test('maintainer provenance and runtime checks', async t => {
  const guide = `---\nprovenance: original\nreviewed: 2026-01-01\n---\n## Purpose and Boundaries\n## Change Impact Map\n## Discovery Contract\n## Evaluation Plan\n## Provenance\nNo material external source was reused.\n## Review Status\n`;
  const cases = [
    ['valid guide', value => value, true],
    ['invalid provenance', value => value.replace('provenance: original','provenance: invalid'), false],
    ['invalid review date', value => value.replace('2026-01-01','yesterday'), false],
    ['missing section', value => value.replace('## Discovery Contract','## Other'), false],
    ['missing source disclaimer', value => value.replace('No material external source was reused.','Nothing stated.'), false],
    ['adapted requires sources', value => value.replace('provenance: original','provenance: adapted'), false],
    ['derived requires adaptation', value => value.replace('provenance: original','provenance: derived').replace('No material external source was reused.','### Sources\n- source `commit: abc`'), false],
  ];
  for (const [name, mutate, valid] of cases) await t.test(name, st => {
    const f = fixture(st);
    f.write('policy.json', {'require-maintainer-guides':true});
    f.write('bundles/example/skills/reference/maintainer/MAINTAINER.md',mutate(guide));
    const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(f.cwd,'policy.json'), PYTHONPATH:actionRoot};
    const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
    assert.equal(native.status === 0, valid, `${native.stdout} ${native.stderr}`);
  });
});

test('global marketplace policy checks fail on mutations', async t => {
  const guide = `---\nprovenance: original\nreviewed: 2026-01-01\n---\n## Purpose and Boundaries\n## Change Impact Map\n## Discovery Contract\n## Evaluation Plan\n## Provenance\nNo material external source was reused.\n## Review Status\n`;
  const cases = [
    ['hidden maintainer directory', f => fs.mkdirSync(path.join(f.cwd,'bundles/example/skills/reference/.maintainer'))],
    ['legacy maintainer artifact', f => f.write('bundles/example/skills/reference/references/eval-plan.md','old')],
    ['runtime links to maintainer', f => f.write('bundles/example/skills/reference/SKILL.md','---\nname: reference\ndescription: test\n---\n[internal](maintainer/MAINTAINER.md)\n')],
    ['skill root eval directory', f => fs.mkdirSync(path.join(f.cwd,'bundles/example/skills/reference/evals'))],
    ['duplicate provenance heading', f => f.write('bundles/example/skills/reference/maintainer/MAINTAINER.md',guide+'\n## Provenance\nagain\n')],
    ['missing review date', f => f.write('bundles/example/skills/reference/maintainer/MAINTAINER.md',guide.replace('reviewed: 2026-01-01\n',''))],
  ];
  for (const [name, mutate] of cases) await t.test(name, st => {
    const f = fixture(st);
    f.write('policy.json', {'require-maintainer-guides':true});
    f.write('bundles/example/skills/reference/maintainer/MAINTAINER.md',guide);
    mutate(f);
    const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(f.cwd,'policy.json'), PYTHONPATH:actionRoot};
    const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
    assert.notEqual(native.status, 0, `${native.stdout} ${native.stderr}`);
  });
});

test('discovery ignores lower-case vendor skill filenames', t => {
  const f = fixture(t);
  f.write('bundles/example/references/vendor/skills/other/skill.md', '---\nname: wrong\n---\n');
  const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(actionRoot,'src','skillkit','data','presets','default.json'), PYTHONPATH:actionRoot};
  const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
  assert.equal(native.status, 0, native.stdout + native.stderr);
});

test('exceptions, scope and reference traversal', async t => {
  const cases = [
    ['legacy boundary exception is advisory', f => {
      f.write('policy.json', {'legacy-external-reference-skills':['bundles/example/skills/reference/SKILL.md']});
      f.write('bundles/example/skills/reference/SKILL.md','---\nname: reference\ndescription: test\n---\n[legacy](../outside)\n');
    }, 0, 1],
    ['explicit naming exception', f => f.write('policy.json', {'enforce-action-names':true,'skill-action-prefixes':['create'],'skill-name-exceptions':['reference']}), 0, 0],
    ['retired references excluded in maintainer', f => {
      f.write('policy.json', {'retired-skill-ids':['old-skill'],'reference-scan-paths':['bundles']});
      f.write('bundles/example/skills/reference/maintainer/example.md','/skills/old-skill\n');
    }, 0, 0],
    ['retired reference behind internal directory symlink', f => {
      f.write('policy.json', {'retired-skill-ids':['old-skill'],'reference-scan-paths':['scan']});
      f.write('docs/example.md','/skills/old-skill\n');
      fs.mkdirSync(path.join(f.cwd,'scan'));
      fs.symlinkSync(path.join(f.cwd,'docs'),path.join(f.cwd,'scan/docs'),'dir');
    }, 1, null],
  ];
  for (const [name, mutate, status, warningCount] of cases) await t.test(name, st => {
    const f = fixture(st);
    f.write('policy.json', {});
    mutate(f);
    const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(f.cwd,'policy.json'), PYTHONPATH:actionRoot};
    const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
    assert.equal(native.status,status, `native: ${native.stdout} ${native.stderr}`);
    if (warningCount !== null) {
      assert.equal(JSON.parse(native.stdout).warnings.length, warningCount);
    }
  });
});

test('targeted skill and plugin scopes', t => {
  const f = fixture(t);
  f.write('bundles/example/skills/other/SKILL.md','---\nname: wrong\ndescription: test\n---\nBody\n');
  const base = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(actionRoot,'src','skillkit','data','presets','default.json'), PYTHONPATH:actionRoot};
  for (const [target, expected] of [['bundles/example/skills/reference',0],['bundles/example',1]]) {
    const env = {...base, MARKETPLACE_TARGET:target};
    const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd(),target=os.environ["MARKETPLACE_TARGET"]); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
    assert.equal(native.status,expected, native.stdout + native.stderr);
  }
});

test('reference scans reject outside symlinks and terminate on cycles', t => {
  const f = fixture(t);
  const external = fs.mkdtempSync(path.join(os.tmpdir(),'marketplace-outside-'));
  t.after(() => fs.rmSync(external,{recursive:true,force:true,maxRetries:3,retryDelay:100}));
  f.write('policy.json', {'retired-skill-ids':['old-skill'],'reference-scan-paths':['scan']});
  fs.mkdirSync(path.join(f.cwd,'scan'));
  fs.symlinkSync(path.join(f.cwd,'scan'),path.join(f.cwd,'scan/cycle'),'dir');
  fs.symlinkSync(external,path.join(f.cwd,'scan/outside'),'dir');
  const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(f.cwd,'policy.json'), PYTHONPATH:actionRoot};
  const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8',timeout:10000});
  assert.equal(native.status, 1, native.stderr);
  assert.ok(JSON.parse(native.stdout).errors.some(e => e.rule === 'reference-scan-boundary'));
});

test('size recommendations at and beyond the thresholds', async t => {
  const cases = [
    ['at limits',391,20000,0],
    ['metadata over limit',395,20000,1],
    ['body over limit',391,20004,1],
    ['both over limit',395,20004,1],
  ];
  for (const [name,descriptionLength,bodyBytes,expected] of cases) await t.test(name, st => {
    const f = fixture(st);
    f.write('bundles/example/skills/reference/SKILL.md',`---\nname: reference\ndescription: ${'a'.repeat(descriptionLength)}\n---\n${'a'.repeat(bodyBytes-1)}\n`);
    const env = {...process.env, MARKETPLACE_ROOT:f.cwd, MARKETPLACE_PLUGIN_DIRECTORY:'bundles', MARKETPLACE_VALIDATION_POLICY:path.join(actionRoot,'src','skillkit','data','presets','default.json'), PYTHONPATH:actionRoot, FAKE_PROPERTIES:JSON.stringify({name:'reference',description:'a'.repeat(descriptionLength)})};
    const native = spawnSync('python3',['-c','import json,os; from skillkit.rules import check; r=check(os.getcwd()); print(json.dumps(r)); raise SystemExit(bool(r["errors"]) or not r["passed"])'],{cwd:f.cwd,env,encoding:'utf8'});
    assert.equal(native.status,0,native.stderr);
    assert.equal(JSON.parse(native.stdout).warnings.length,expected);
  });
});
