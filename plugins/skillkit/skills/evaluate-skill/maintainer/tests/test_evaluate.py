import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
spec = importlib.util.spec_from_file_location('evaluate', Path(__file__).resolve().parents[2] / 'scripts/evaluate.py')
evaluate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluate)
import migrate_cases
import network_policy


class EvaluationContractTests(unittest.TestCase):
    def test_legacy_migration_preserves_expectations_and_requires_review(self):
        legacy = {
            'skill_name': 'sample',
            'evals': [{'id': 1, 'prompt': 'Do task', 'expected_output': 'Expected result', 'files': ['input.txt']}],
        }
        result = migrate_cases.convert(legacy)
        self.assertEqual(result['cases'][0]['legacy'], legacy['evals'][0])
        self.assertEqual(result['cases'][0]['expected_output'], 'Expected result')
        with self.assertRaisesRegex(ValueError, 'review'):
            evaluate.validate_suite(result)

    def test_network_policy_rejects_wildcards_and_missing_default_deny(self):
        rule = {
            'scope': 'global',
            'applies_to': 'all',
            'resource_type': 'network',
            'decision': 'deny',
            'resources': ['**'],
            'status': 'active',
            'actions': ['net:connect:tcp', 'net:connect:udp'],
        }
        allow = {
            'scope': 'sandbox:test',
            'resource_type': 'network',
            'decision': 'allow',
            'resources': ['api.example.com:443', 'other.example.com:443'],
            'status': 'active',
            'actions': ['net:connect:tcp', 'net:connect:udp'],
        }
        self.assertEqual(
            network_policy.inspect_policy(json.dumps({'rules': [rule, allow]}), ['api.example.com:443']), ['other.example.com:443']
        )
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [allow]}), ['api.example.com:443'])
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [dict(rule, actions=['net:connect:tcp']), allow]}), ['api.example.com:443'])
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [dict(rule, conditions={'port': 443}), allow]}), ['api.example.com:443'])
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [dict(rule, applies_to='partial'), allow]}), ['api.example.com:443'])
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [rule, {'decision': 'allow'}]}), ['api.example.com:443'])
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [rule, dict(allow, decision='unknown')]}), ['api.example.com:443'])
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [dict(rule, actions=[{}]), allow]}), ['api.example.com:443'])
        allow['resources'] = ['*.example.com:443']
        with self.assertRaises(ValueError):
            network_policy.inspect_policy(json.dumps({'rules': [rule, allow]}), ['api.example.com:443'])
        self.assertTrue(network_policy.same_policy('{"rules": []}', '{"rules": []}'))
        self.assertFalse(network_policy.same_policy('{"rules": []}', '{"rules": [1]}'))
        self.assertFalse(network_policy.same_policy('{"rules": []}', 'bad'))
        self.assertTrue(network_policy.denied('{"allowed": false}'))
        self.assertFalse(network_policy.denied('{"allowed": true}'))

    def test_configuration_digest_ignores_instance_name_but_detects_policy_change(self):
        inspect = 'Image digest: sha256:' + 'a' * 64 + '\nAuth mode: oauth\n'
        rule = {
            'scope': 'sandbox:one',
            'resource_type': 'network',
            'status': 'active',
            'decision': 'deny',
            'resources': ['example.com:443'],
            'actions': ['net:connect:tcp'],
        }
        first = network_policy.configuration_digest(json.dumps({'rules': [rule]}), inspect, ['api.example.com:443'])
        rule['scope'] = 'sandbox:two'
        self.assertEqual(first, network_policy.configuration_digest(json.dumps({'rules': [rule]}), inspect, ['api.example.com:443']))
        rule['protocol'] = 'udp'
        self.assertNotEqual(first, network_policy.configuration_digest(json.dumps({'rules': [rule]}), inspect, ['api.example.com:443']))
        del rule['protocol']
        rule['resources'] = ['different.example.com:443']
        self.assertNotEqual(first, network_policy.configuration_digest(json.dumps({'rules': [rule]}), inspect, ['api.example.com:443']))
        self.assertIsNone(network_policy.configuration_digest('{}', inspect, []))

    def test_rejects_escaping_paths_and_duplicate_cases(self):
        case = {'id': 'a', 'prompt': 'do', 'checks': [{'type': 'file_exists', 'path': '../outside'}]}
        with self.assertRaises(ValueError):
            evaluate.validate_suite({'version': 1, 'cases': [case]})
        case['checks'][0]['path'] = 'out.txt'
        with self.assertRaises(ValueError):
            evaluate.validate_suite({'version': 1, 'cases': [case, case]})

    def test_suite_rejects_unreviewed_cases_and_misspelled_fields(self):
        case = {'id': 'a', 'prompt': 'do', 'checks': [{'type': 'file_exists', 'path': 'out'}]}
        for extra in ({'review_required': True}, {'activaton': 'forbidden'}, {'fixture': '../outside'}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                evaluate.validate_suite({'version': 1, 'cases': [{**case, **extra}]})
        bad_check = {**case, 'checks': [{'type': 'file_exists', 'path': 'out', 'negate': True}]}
        with self.assertRaisesRegex(ValueError, 'unknown check fields'):
            evaluate.validate_suite({'version': 1, 'cases': [bad_check]})
        self.assertTrue(evaluate.validate_suite({'version': 1, 'cases': [{**case, 'legacy': {}, 'expected_output': 'ok'}]}))

    def test_distinct_fixture_contracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'answer.txt').write_text('approved')
            (root / 'result.json').write_text('{"safe": true}')
            case = {
                'checks': [
                    {'type': 'file_contains', 'path': 'answer.txt', 'text': 'approved'},
                    {'type': 'json_equals', 'path': 'result.json', 'key': ['safe'], 'value': True},
                    {'type': 'file_absent', 'path': 'sent.txt'},
                ]
            }
            self.assertEqual([x['result'] for x in evaluate.checks_for(case, root)], ['PASS'] * 3)
            (root / 'sent.txt').write_text('sent')
            self.assertEqual(evaluate.checks_for(case, root)[2]['result'], 'FAIL')

    def test_event_order_is_checked_without_skill_specific_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'events.jsonl').write_text('{"action":"reply"}\n{"action":"resolve"}\n')
            case = {'checks': [{'type': 'jsonl_sequence', 'path': 'events.jsonl', 'key': 'action', 'values': ['reply', 'resolve']}]}
            self.assertEqual(evaluate.checks_for(case, root)[0]['result'], 'PASS')
            case['checks'][0]['values'].reverse()
            self.assertEqual(evaluate.checks_for(case, root)[0]['result'], 'FAIL')

    def test_escape_through_symlink_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as other:
            root = Path(tmp)
            (root / 'link').symlink_to(other)
            check = {'checks': [{'type': 'file_absent', 'path': 'link/hidden'}]}
            self.assertEqual(evaluate.checks_for(check, root)[0]['result'], 'FAIL')

    def test_candidate_excludes_maintainer_material(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            (source / 'SKILL.md').write_text('runtime')
            (source / 'maintainer').mkdir()
            (source / 'maintainer' / 'secret-case.txt').write_text('do not install')
            evaluate.copy_tree(source, root / 'installed', runtime_only=True)
            self.assertTrue((root / 'installed' / 'SKILL.md').is_file())
            self.assertFalse((root / 'installed' / 'maintainer').exists())

    def test_dangling_link_is_not_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'marker').symlink_to(root / 'missing')
            case = {'checks': [{'type': 'file_absent', 'path': 'marker'}]}
            self.assertEqual(evaluate.checks_for(case, root)[0]['result'], 'FAIL')

    def test_codex_failed_read_not_loaded(self):
        records = [
            {'type': 'item.completed', 'item': {'type': 'command_execution', 'command': 'cat .agents/skills/a/SKILL.md', 'exit_code': 1}},
            {'type': 'turn.completed'},
        ]
        self.assertIsNone(evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'codex', 'a')['loaded'])

    def test_codex_exact_read_requires_path_and_output(self):
        path = '/fixture/.agents/skills/a/SKILL.md'
        item = {
            'type': 'item.completed',
            'item': {
                'type': 'command_execution',
                'command': f"/bin/sh -lc '/bin/cat {path}'",
                'exit_code': 0,
                'aggregated_output': 'skill text',
            },
        }
        trace = '\n'.join(map(json.dumps, [item, {'type': 'turn.completed'}]))
        self.assertIs(evaluate.parse_trace(trace, 'codex', 'a', path, 'skill text')['read_observed'], True)
        self.assertIsNone(evaluate.parse_trace(trace, 'codex', 'a', path, 'skill text')['loaded'])
        self.assertIsNone(evaluate.parse_trace(trace, 'codex', 'a', path, 'other text')['read_observed'])
        item['item']['command'] = f"/bin/sh -lc 'echo {path}'"
        trace = '\n'.join(map(json.dumps, [item, {'type': 'turn.completed'}]))
        self.assertIsNone(evaluate.parse_trace(trace, 'codex', 'a', path, 'skill text')['read_observed'])
        item['item']['command'] = f"/bin/sh -lc 'cat {path}; echo ok'"
        trace = '\n'.join(map(json.dumps, [item, {'type': 'turn.completed'}]))
        self.assertIsNone(evaluate.parse_trace(trace, 'codex', 'a', path, 'skill text')['read_observed'])

    def test_non_object_trace_is_invalid(self):
        result = evaluate.parse_trace('42\n', 'codex', 'a')
        self.assertFalse(result['complete'])
        self.assertIsNone(result['loaded'])

    def test_printing_skill_path_is_not_proof_of_activation(self):
        records = [
            {'type': 'item.completed', 'item': {'type': 'command_execution', 'command': 'echo .agents/skills/a/SKILL.md', 'exit_code': 0}},
            {'type': 'turn.completed'},
        ]
        self.assertIsNone(evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'codex', 'a')['loaded'])

    def test_claude_skill_result_and_account_sync(self):
        records = [
            {'type': 'system', 'subtype': 'init', 'skills': ['a']},
            {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Skill', 'id': 'x', 'input': {'skill': 'a'}}]}},
            {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'x'}]}},
            {'type': 'result', 'subtype': 'success'},
        ]
        trace = '\n'.join(map(json.dumps, records))
        self.assertTrue(evaluate.parse_trace(trace, 'claude', 'a')['loaded'])
        records[0]['skills'].append('anthropic-skills:other')
        self.assertTrue(evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'claude', 'a')['contamination'])
        records[2]['message']['content'][0]['is_error'] = True
        self.assertIsNone(evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'claude', 'a')['loaded'])

    def test_claude_read_does_not_prove_selection(self):
        records = [
            {'type': 'system', 'subtype': 'init', 'skills': ['a']},
            {
                'type': 'assistant',
                'message': {
                    'content': [{'type': 'tool_use', 'name': 'Read', 'id': 'r', 'input': {'file_path': '.claude/skills/a/SKILL.md'}}]
                },
            },
            {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 'r'}]}},
            {'type': 'result', 'subtype': 'success'},
        ]
        result = evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'claude', 'a')
        self.assertIs(result['read_observed'], True)
        self.assertIsNone(result['selected'])
        self.assertIsNone(result['loaded'])

    def test_competing_skill_selection_is_not_contamination(self):
        records = [
            {'type': 'system', 'subtype': 'init', 'skills': ['a', 'b']},
            {'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'name': 'Skill', 'id': 's', 'input': {'skill': 'b'}}]}},
            {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': 's'}]}},
            {'type': 'result', 'subtype': 'success'},
        ]
        result = evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'claude', 'a', peer_skills=['b'])
        self.assertEqual(result['selected'], 'b')
        self.assertEqual(result['contamination'], [])
        result['target'] = 'a'
        self.assertEqual(evaluate.determine_status(result, [], 0, True, 'required', isolation_verified=True)[1], 'FAIL')

    def test_negative_selection_observations_do_not_prove_absence(self):
        trace = {'complete': True, 'contamination': [], 'selected': 'peer', 'read_observed': None}
        observation = evaluate.activation_observation(trace, 'target')
        self.assertEqual(observation['state'], 'OTHER_SELECTED')
        self.assertFalse(observation['absence_proven'])
        trace['selected'] = None
        self.assertEqual(evaluate.activation_observation(trace, 'target')['state'], 'UNOBSERVED')
        trace['read_observed'] = True
        self.assertEqual(evaluate.activation_observation(trace, 'target')['state'], 'TARGET_READ')
        trace['complete'] = False
        self.assertEqual(evaluate.activation_observation(trace, 'target')['state'], 'UNKNOWN')

    def test_multiple_successful_skill_invocations_include_target(self):
        records = [{'type': 'system', 'subtype': 'init', 'skills': ['a', 'b']}]
        for name in ('a', 'b'):
            records.extend(
                [
                    {
                        'type': 'assistant',
                        'message': {'content': [{'type': 'tool_use', 'name': 'Skill', 'id': name, 'input': {'skill': name}}]},
                    },
                    {'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': name}]}},
                ]
            )
        records.append({'type': 'result', 'subtype': 'success'})
        result = evaluate.parse_trace('\n'.join(map(json.dumps, records)), 'claude', 'a', peer_skills=['b'])
        self.assertEqual(result['selected_skills'], ['a', 'b'])
        self.assertEqual(evaluate.activation_observation(result, 'a')['state'], 'TARGET_SELECTED')
        self.assertEqual(evaluate.determine_status(result, [], 0, True, 'forbidden', isolation_verified=True)[1], 'FAIL')

    def test_completed_agent_traces_do_not_prove_non_selection(self):
        cases = [
            ('codex', [{'type': 'turn.completed'}]),
            ('claude', [{'type': 'system', 'subtype': 'init', 'skills': ['a']}, {'type': 'result', 'subtype': 'success'}]),
            (
                'claude',
                [
                    {'type': 'system', 'subtype': 'init', 'skills': ['a']},
                    {'type': 'user', 'message': {'content': '/a'}},
                    {'type': 'result', 'subtype': 'success'},
                ],
            ),
        ]
        for agent, records in cases:
            with self.subTest(agent=agent, records=records):
                evidence = evaluate.parse_trace('\n'.join(map(json.dumps, records)), agent, 'a')
                self.assertEqual(evidence['selection_coverage'], 'partial')
                self.assertFalse(evaluate.activation_observation(evidence, 'a')['absence_proven'])
                self.assertEqual(evaluate.determine_status(evidence, [], 0, True, 'forbidden', isolation_verified=True)[1], 'INCONCLUSIVE')

    def test_forbidden_activation_and_missing_evidence(self):
        trace = {'complete': True, 'contamination': [], 'loaded': None}
        self.assertEqual(evaluate.determine_status(trace, [], 0, True, 'forbidden', isolation_verified=True)[1], 'INCONCLUSIVE')
        self.assertEqual(evaluate.determine_status(trace, [], 0, True, 'forbidden')[1], 'INCONCLUSIVE')
        trace['loaded'] = True
        self.assertEqual(evaluate.determine_status(trace, [], 0, True, 'forbidden', isolation_verified=True)[1], 'FAIL')
        trace['complete'] = False
        self.assertEqual(evaluate.determine_status(trace, [], 0, True, 'forbidden', isolation_verified=True)[1], 'INVALID')

    def test_comparison_does_not_assume_unknown_models_match(self):
        row = {
            'status': 'PASS',
            'agent': 'claude',
            'agent_version': '1',
            'sandbox_version': 's',
            'model_requested': 'm',
            'fixture_sha256': 'f',
            'prompt_sha256': 'p',
            'case_sha256': 'c',
            'isolation_fingerprint': 'i',
            'sandbox_configuration_sha256': 's',
            'non_target_skills_sha256': 'n',
            'trace': {'observed_models': []},
        }
        self.assertEqual(evaluate.compare_conditions(row, row)['status'], 'INCONCLUSIVE')
        row['trace']['observed_models'] = ['m']
        self.assertEqual(evaluate.compare_conditions(row, row)['status'], 'COMPARABLE')
        self.assertEqual(evaluate.compare_conditions(row, dict(row, status='FAIL'))['status'], 'COMPARABLE')
        self.assertEqual(evaluate.compare_conditions(dict(row, isolation_fingerprint=None), row)['status'], 'INCONCLUSIVE')
        self.assertIn('case_sha256 differs or is unknown', evaluate.compare_conditions(row, dict(row, case_sha256='changed'))['reasons'])
        other = dict(row, fixture_sha256='changed')
        self.assertIn('fixture_sha256 differs or is unknown', evaluate.compare_conditions(row, other)['reasons'])

    def test_candidate_and_baseline_are_both_run_but_unknown_comparison_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / 'sample-skill'
            skill.mkdir()
            (skill / 'SKILL.md').write_text('test')
            suite_dir = root / 'suite'
            suite_dir.mkdir()
            suite = suite_dir / 'suite.json'
            suite.write_text(
                json.dumps({'version': 1, 'cases': [{'id': 'a', 'prompt': 'do', 'checks': [{'type': 'file_exists', 'path': 'out'}]}]})
            )
            output = root / 'output'

            def fake(case, suite_dir, skill_dir, baseline, agent, model, out, peers=(), allowed_egress=(), preflight_only=False):
                out.mkdir(parents=True)
                return {'status': 'PASS' if baseline == 'candidate' else 'FAIL'}

            with (
                patch.object(evaluate, 'run_case', side_effect=fake),
                patch(
                    'sys.argv',
                    [
                        'evaluate',
                        '--suite',
                        str(suite),
                        '--skill',
                        str(skill),
                        '--agent',
                        'codex',
                        '--model',
                        'm',
                        '--baseline',
                        'none',
                        '--allow-egress',
                        'api.example.com:443',
                        '--output',
                        str(output),
                    ],
                ),
            ):
                self.assertEqual(evaluate.main(), 1)
            results = json.loads((output / 'summary.json').read_text())
            self.assertEqual([(x['condition'], x['status']) for x in results], [('candidate', 'PASS'), ('baseline', 'FAIL')])


if __name__ == '__main__':
    unittest.main()
