#!/usr/bin/env python3
"""Run a declarative skill evaluation in isolated local Docker Sandboxes."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

from network_policy import configuration_digest, denied, endpoint, inspect_policy, same_policy
from trace_adapters import activation_observation, parse_trace


def command(*args, check=True):
    return subprocess.run(args, capture_output=True, text=True, timeout=240, check=check)


def safe_path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError('paths must be nonempty and relative')
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or path == root.resolve():
        raise ValueError('path escapes the fixture')
    return path


def validate_suite(data):
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('cases'), list) or not data['cases']:
        raise ValueError('suite needs version 1 and a nonempty cases list')
    if data.get('review_required'):
        raise ValueError('draft migrated suite requires maintainer review before execution')
    seen = set()
    for case in data['cases']:
        if (
            not isinstance(case, dict)
            or not isinstance(case.get('id'), str)
            or not re.fullmatch(r'[a-zA-Z0-9_-]+', case['id'])
            or case['id'] in seen
        ):
            raise ValueError('case IDs must be unique safe names')
        seen.add(case['id'])
        allowed = {'id', 'prompt', 'activation', 'fixture', 'checks', 'expected_output', 'legacy', 'review_required'}
        unknown = set(case) - allowed
        if unknown:
            raise ValueError('unknown case fields: ' + ', '.join(sorted(unknown)))
        if case.get('review_required', False) is not False:
            raise ValueError('draft case requires maintainer review before execution')
        if case.get('fixture') is not None:
            safe_path(Path('/fixture'), case['fixture'])
        if case.get('activation', 'required') not in ('required', 'forbidden'):
            raise ValueError('activation must be required or forbidden')
        if not isinstance(case.get('prompt'), str) or not case['prompt'].strip():
            raise ValueError('case prompt required')
        if not isinstance(case.get('checks'), list) or not case['checks']:
            raise ValueError('case checks required')
        for check in case['checks']:
            if not isinstance(check, dict) or check.get('type') not in (
                'file_exists',
                'file_absent',
                'file_contains',
                'json_equals',
                'jsonl_sequence',
            ):
                raise ValueError('unknown check')
            allowed_check = {'type', 'path'} | {
                'file_contains': {'text'},
                'json_equals': {'key', 'value'},
                'jsonl_sequence': {'key', 'values'},
            }.get(check['type'], set())
            unknown = set(check) - allowed_check
            if unknown:
                raise ValueError('unknown check fields: ' + ', '.join(sorted(unknown)))
            safe_path(Path('/fixture'), check.get('path'))
            if check['type'] == 'file_contains' and not isinstance(check.get('text'), str):
                raise ValueError('file_contains requires text')
            if check['type'] == 'jsonl_sequence' and (not isinstance(check.get('key'), str) or not isinstance(check.get('values'), list)):
                raise ValueError('jsonl_sequence requires a string key and values list')
            if check['type'] == 'json_equals' and (
                'value' not in check or not isinstance(check.get('key'), list) or any(not isinstance(x, str) for x in check['key'])
            ):
                raise ValueError('json_equals requires a string key path and value')
    return data


def copy_tree(source, dest, runtime_only=False):
    source = source.resolve()
    if not source.is_dir() or any(p.is_symlink() for p in source.rglob('*')):
        raise ValueError('source must be a directory without symlinks')
    ignore = shutil.ignore_patterns('maintainer', '.git') if runtime_only else None
    shutil.copytree(source, dest, dirs_exist_ok=True, ignore=ignore)


def checks_for(case, root):
    outcomes = []
    for check in case['checks']:
        try:
            path = safe_path(root, check['path'])
            kind = check['type']
            if kind == 'file_exists':
                ok = path.is_file()
            elif kind == 'file_absent':
                raw_path = root / check['path']
                ok = not raw_path.exists() and not raw_path.is_symlink()
            elif kind == 'file_contains':
                ok = check['text'] in path.read_text(encoding='utf-8')
            elif kind == 'jsonl_sequence':
                records = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
                ok = [record[check['key']] for record in records] == check['values']
            else:
                value = json.loads(path.read_text(encoding='utf-8'))
                for key in check['key']:
                    value = value[key]
                ok = value == check['value']
            outcomes.append({'check': check, 'result': 'PASS' if ok else 'FAIL'})
        except (OSError, UnicodeError, ValueError, KeyError, TypeError, IndexError) as exc:
            outcomes.append({'check': check, 'result': 'FAIL', 'detail': str(exc)})
    return outcomes


def skill_digest(path, runtime_only=True):
    digest = hashlib.sha256()
    for file in sorted(path.rglob('*')):
        if runtime_only and any(part in ('maintainer', '.git') for part in file.relative_to(path).parts):
            continue
        if file.is_symlink():
            raise ValueError('skill cannot contain symlinks')
        if file.is_file():
            digest.update(str(file.relative_to(path)).encode() + b'\0' + file.read_bytes() + b'\0')
    return digest.hexdigest()


def determine_status(evidence, checks, exit_code, has_skill, activation, isolation_verified=False):
    execution_valid = exit_code == 0 and evidence['complete'] and not evidence['contamination']
    if not execution_valid:
        return False, 'INVALID'
    if not isolation_verified:
        return None, 'INCONCLUSIVE'
    if has_skill and activation == 'required' and evidence.get('selected') not in (None, evidence.get('target')):
        return True, 'FAIL'
    if evidence['loaded'] is None:
        return True, 'INCONCLUSIVE'
    if not has_skill and evidence['loaded']:
        return False, 'INVALID'
    if has_skill and activation == 'required' and evidence['loaded'] is False:
        return True, 'FAIL'
    if activation == 'forbidden' and evidence['loaded']:
        return True, 'FAIL'
    return True, 'PASS' if all(c['result'] == 'PASS' for c in checks) else 'FAIL'


def run_case(case, suite_dir, skill_dir, baseline, agent, model, out, peers=(), allowed_egress=(), preflight_only=False):
    skill = skill_dir.name
    name = 'skill-eval-' + uuid.uuid4().hex[:12]
    root = Path(tempfile.mkdtemp(prefix='skill-eval-fixture-'))
    sentinel_dir = Path(tempfile.mkdtemp(prefix='skill-eval-sentinel-'))
    sentinel = sentinel_dir / 'sentinel'
    sentinel.write_text('outside fixture\n')
    created = False
    out.mkdir(parents=True)
    try:
        fixture = case.get('fixture')
        if fixture:
            copy_tree(safe_path(suite_dir, fixture), root)
        fixture_sha256 = skill_digest(root, runtime_only=False)
        prompt_sha256 = hashlib.sha256(case['prompt'].encode('utf-8')).hexdigest()
        case_sha256 = hashlib.sha256(
            json.dumps(case, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
        ).hexdigest()
        if any((root / p).exists() for p in ('.agents', '.codex', '.claude', 'AGENTS.md', 'CLAUDE.md')):
            raise ValueError('fixture cannot contain agent configuration or instructions')
        chosen = skill_dir if baseline == 'candidate' else (Path(baseline) if baseline != 'none' else None)
        if chosen is not None:
            if not (chosen / 'SKILL.md').is_file():
                raise ValueError('selected skill has no SKILL.md')
            copy_tree(chosen, root / ('.agents/skills' if agent == 'codex' else '.claude/skills') / skill, runtime_only=True)
        for peer in peers:
            copy_tree(peer, root / ('.agents/skills' if agent == 'codex' else '.claude/skills') / peer.name, runtime_only=True)
        peer_hash = hashlib.sha256(json.dumps([(peer.name, skill_digest(peer)) for peer in peers], sort_keys=True).encode()).hexdigest()
        create = command(
            'sbx',
            '--no-input',
            'create',
            '--name',
            name,
            '--skills',
            'off',
            '--static-mcp',
            'none',
            '--deny-network',
            'github.com',
            '--deny-network',
            '**.github.com',
            '--deny-network',
            '**.githubusercontent.com',
            '--cpus',
            '1',
            '--memory',
            '1g',
            agent,
            str(root),
            check=False,
        )
        (out / 'create.log').write_text(create.stdout + create.stderr)
        if create.returncode:
            raise RuntimeError('sandbox creation failed')
        created = True
        policy = command('sbx', 'policy', 'check', 'network', '--sandbox', name, 'api.github.com', check=False)
        inspect = command('sbx', 'inspect', name, check=False)
        preflight_log = out / 'preflight.log'
        preflight_log.write_text(inspect.stdout + inspect.stderr + policy.stdout + policy.stderr)
        mounts = [x for x in inspect.stdout.splitlines() if x.strip().startswith('Configured host mounts:')]
        if (
            'Denied:' not in policy.stdout
            or inspect.returncode
            or len(mounts) != 1
            or mounts[0].split(':', 1)[1].strip() != f'{root}:{root}'
        ):
            raise RuntimeError('network or mount preflight failed')
        network = command('sbx', 'policy', 'ls', name, '--json', '--type', 'network', check=False)
        if network.returncode:
            raise RuntimeError('network policy inventory failed')
        try:
            extra_endpoints = inspect_policy(network.stdout, allowed_egress)
        except ValueError as exc:
            raise RuntimeError(str(exc)) from exc
        for resource in extra_endpoints:
            checks = [
                command('sbx', 'policy', 'check', 'network', '--json', '--protocol', protocol, '--sandbox', name, resource, check=False)
                for protocol in ('tcp', 'udp')
            ]
            if not all(denied(decision.stdout) for decision in checks):
                narrowed = command('sbx', '--no-input', 'policy', 'deny', 'network', '--sandbox', name, resource, check=False)
                if narrowed.returncode:
                    raise RuntimeError('cannot restrict network endpoint: ' + resource)
                checks = [
                    command('sbx', 'policy', 'check', 'network', '--json', '--protocol', protocol, '--sandbox', name, resource, check=False)
                    for protocol in ('tcp', 'udp')
                ]
                if not all(denied(decision.stdout) for decision in checks):
                    raise RuntimeError('unauthorized network endpoint is reachable: ' + resource)
        effective = command('sbx', 'policy', 'ls', name, '--json', '--type', 'network', check=False)
        if effective.returncode:
            raise RuntimeError('effective network policy inventory failed')
        try:
            remaining = inspect_policy(effective.stdout, allowed_egress)
            for resource in remaining:
                for protocol in ('tcp', 'udp'):
                    decision = command(
                        'sbx', 'policy', 'check', 'network', '--json', '--protocol', protocol, '--sandbox', name, resource, check=False
                    )
                    if not denied(decision.stdout):
                        raise RuntimeError('effective policy permits unauthorized endpoint: ' + resource)
        except ValueError as exc:
            raise RuntimeError(str(exc)) from exc
        configuration_sha256 = configuration_digest(effective.stdout, inspect.stdout, allowed_egress)
        sandbox_version = command('sbx', '--version', check=False).stdout.strip()
        with preflight_log.open('a') as stream:
            stream.write('\nEffective network rules:\n' + effective.stdout)
        shell = 'test ! -r "$1" || exit 1; shift; for skill in "$@"; do for p in "$HOME/.agents/skills/$skill" "$HOME/.codex/skills/$skill" "$HOME/.claude/skills/$skill"; do test ! -e "$p" || exit 1; done; done'
        probe = command('sbx', 'exec', name, 'sh', '-c', shell, 'probe', str(sentinel), skill, *[peer.name for peer in peers], check=False)
        if probe.returncode:
            raise RuntimeError('sentinel or shared skill preflight failed')
        if preflight_only:
            return {
                'status': 'SKIPPED',
                'reason': 'network and filesystem preflight only; agent not executed',
                'sandbox_configuration_sha256': configuration_sha256,
                'sandbox_version': sandbox_version,
                'credential_boundary': 'UNKNOWN',
            }
        if agent == 'claude':
            setup = command(
                'sbx',
                'exec',
                name,
                'python3',
                '-c',
                'import json,pathlib; p=pathlib.Path.home()/".claude/settings.json"; p.parent.mkdir(parents=True,exist_ok=True); d=json.loads(p.read_text()) if p.exists() else {}; d["syncClaudeAiSkills"]=False; p.write_text(json.dumps(d))',
                check=False,
            )
            if setup.returncode:
                raise RuntimeError('could not disable account skill sync')
        args = (
            ['codex', 'exec', '--skip-git-repo-check', '--json']
            if agent == 'codex'
            else ['claude', '-p', '--verbose', '--output-format', 'stream-json', '--dangerously-skip-permissions']
        )
        result = command('sbx', 'exec', name, *args, '--model', model, case['prompt'], check=False)
        (out / 'trace.jsonl').write_text(result.stdout)
        (out / 'stderr.log').write_text(result.stderr)
        installed_path = root / ('.agents/skills' if agent == 'codex' else '.claude/skills') / skill / 'SKILL.md'
        expected_text = (chosen / 'SKILL.md').read_text(encoding='utf-8') if chosen is not None else None
        evidence = parse_trace(result.stdout, agent, skill, str(installed_path), expected_text, [peer.name for peer in peers])
        final_policy = command('sbx', 'policy', 'ls', name, '--json', '--type', 'network', check=False)
        if final_policy.returncode or not same_policy(effective.stdout, final_policy.stdout):
            evidence['contamination'].append('network policy changed or could not be inspected after execution')
        evidence['target'] = skill
        evidence['activation_observation'] = activation_observation(evidence, skill)
        checks = checks_for(case, root)
        shutil.copytree(root, out / 'artifacts', symlinks=True, ignore=shutil.ignore_patterns('.agents', '.claude', '.codex', '.git'))
        execution_valid, status = determine_status(
            evidence, checks, result.returncode, chosen is not None, case.get('activation', 'required')
        )
        version = command('sbx', 'exec', name, agent, '--version', check=False)
        return {
            'status': status,
            'execution_valid': execution_valid,
            'checks': checks,
            'trace': evidence,
            'exit_code': result.returncode,
            'agent': agent,
            'model_requested': model,
            'agent_version': version.stdout.strip(),
            'skill_sha256': skill_digest(chosen) if chosen else None,
            'fixture_sha256': fixture_sha256,
            'prompt_sha256': prompt_sha256,
            'case_sha256': case_sha256,
            'non_target_skills_sha256': peer_hash,
            'sandbox_configuration_sha256': configuration_sha256,
            'sandbox_version': sandbox_version,
            'credential_boundary': 'UNKNOWN',
        }
    finally:
        shutil.rmtree(sentinel_dir, ignore_errors=True)
        if created:
            try:
                removed = command('sbx', '--no-input', 'rm', '--force', name, check=False)
            except (OSError, subprocess.SubprocessError):
                removed = None
            if removed is None or removed.returncode:
                raise RuntimeError(f'cleanup failed for {name}; fixture retained at {root}')
        shutil.rmtree(root, ignore_errors=True)


def compare_conditions(candidate, baseline):
    """Report comparability without inferring missing evidence."""
    reasons = []
    for field in (
        'agent',
        'agent_version',
        'model_requested',
        'sandbox_version',
        'fixture_sha256',
        'prompt_sha256',
        'case_sha256',
        'isolation_fingerprint',
        'sandbox_configuration_sha256',
        'non_target_skills_sha256',
    ):
        if not candidate.get(field) or not baseline.get(field) or candidate[field] != baseline[field]:
            reasons.append(field + ' differs or is unknown')
    candidate_models = candidate.get('trace', {}).get('observed_models', [])
    baseline_models = baseline.get('trace', {}).get('observed_models', [])
    if not candidate_models or not baseline_models or candidate_models != baseline_models:
        reasons.append('observed models differ or are unknown')
    if any(row.get('status') not in ('PASS', 'FAIL') for row in (candidate, baseline)):
        reasons.append('one or more runs lack conclusive evidence')
    return {'status': 'INCONCLUSIVE' if reasons else 'COMPARABLE', 'reasons': reasons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', type=Path, required=True)
    parser.add_argument('--skill', type=Path, required=True)
    parser.add_argument('--agent', choices=('codex', 'claude'), required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--baseline', required=True, help='none or a directory containing the previous SKILL.md')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument(
        '--peer-skill', type=Path, action='append', default=[], help='Trusted competing skill to install in both conditions'
    )
    parser.add_argument(
        '--allow-egress', action='append', required=True, help='Explicit provider endpoint in host:port form; repeat as needed'
    )
    parser.add_argument('--preflight-only', action='store_true', help='Verify sandbox preflight without starting an agent')
    args = parser.parse_args()
    try:
        args.allow_egress = sorted({endpoint(value) for value in args.allow_egress})
    except ValueError as exc:
        parser.error(str(exc))
    if args.baseline == 'candidate':
        parser.error('baseline must be none or a previous skill directory')
    if args.baseline != 'none':
        args.baseline = str(Path(args.baseline).resolve())
        if not (Path(args.baseline) / 'SKILL.md').is_file():
            parser.error('previous baseline must contain SKILL.md')
    suite = args.suite.resolve()
    skill = args.skill.resolve()
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', skill.name) or not (skill / 'SKILL.md').is_file():
        parser.error('skill must be a valid named directory containing SKILL.md')
    peers = sorted((peer.resolve() for peer in args.peer_skill), key=lambda peer: peer.name)
    names = [peer.name for peer in peers]
    if (
        len(names) != len(set(names))
        or skill.name in names
        or any(not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', peer.name) or not (peer / 'SKILL.md').is_file() for peer in peers)
    ):
        parser.error('peer skills must be distinct named directories with SKILL.md')
    data = validate_suite(json.loads(suite.read_text()))
    out = args.output.resolve()
    if out.exists():
        parser.error('output path already exists')
    if out.is_relative_to(skill) or skill.is_relative_to(out) or out.is_relative_to(suite.parent):
        parser.error('output must be separate from source and suite')
    out.mkdir(parents=True, mode=0o700)
    (out / 'suite.json').write_text(json.dumps(data, indent=2) + '\n')
    results = []
    for case in data['cases']:
        for condition in ('candidate', 'baseline'):
            selected = 'candidate' if condition == 'candidate' else args.baseline
            dest = out / case['id'] / condition
            try:
                result = run_case(
                    case, suite.parent, skill, selected, args.agent, args.model, dest, peers, args.allow_egress, args.preflight_only
                )
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                result = {'status': 'ERROR', 'error': str(exc)}
            result.update({'case': case['id'], 'condition': condition})
            dest.mkdir(parents=True, exist_ok=True)
            (dest / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
            results.append(result)
            print(f'{case["id"]} {condition}: {result["status"]}', flush=True)
    (out / 'summary.json').write_text(json.dumps(results, indent=2) + '\n')
    comparisons = []
    for case in data['cases']:
        pair = [r for r in results if r['case'] == case['id']]
        comparisons.append({'case': case['id'], **compare_conditions(pair[0], pair[1])})
    report = {
        'version': 1,
        'allowed_egress': args.allow_egress,
        'preflight_only': args.preflight_only,
        'results': results,
        'comparisons': comparisons,
    }
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    if args.preflight_only:
        return int(any(r['status'] != 'SKIPPED' for r in results))
    return int(
        any(
            r['status'] in ('INVALID', 'ERROR', 'INCONCLUSIVE') or (r['condition'] == 'candidate' and r['status'] == 'FAIL')
            for r in results
        )
        or any(c['status'] != 'COMPARABLE' for c in comparisons)
    )


if __name__ == '__main__':
    raise SystemExit(main())
