"""Tests for the structured-argument skill script. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as X

HERE = Path(__file__).resolve().parent


class SkillArgsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = X.main()

    def test_argv_rules(self):
        self.assertEqual(X.cli_args({'order-id': 'BK-1001'}, {'v': 1}, ['a b']), ['--order-id', 'BK-1001', '-v', '1', '--', 'a b'])
        self.assertEqual(X.cli_args(['--order-id', 'BK-1001']), ['--order-id', 'BK-1001'])
        with self.assertRaises(ValueError):
            X.cli_args(['x'], positional_args=['y'])

    def test_good_calls_succeed(self):
        self.assertEqual(self.r['cases']['plain']['stdout'], 'BK-1001: shipped')
        self.assertEqual(json.loads(self.r['cases']['json output']['stdout'])['status'], 'refund pending')

    def test_shell_metacharacters_stay_one_value_and_fail_validation(self):
        for name in ('semicolon in a value', 'command substitution'):
            c = self.r['cases'][name]
            self.assertEqual((c['exit_code'], len(c['argv_tail'])), (2, 2), name)

    def test_unexpected_options_and_positionals_are_refused(self):
        for name in ('model-chosen option name', 'abbreviated option', 'positional that looks like an option'):
            self.assertEqual(self.r['cases'][name]['exit_code'], 2, name)

    def test_recordings_show_the_contract_change(self):
        a = json.loads((HERE / 'recorded_adk_2_13_0.json').read_text(encoding='utf-8'))
        b = json.loads((HERE / 'recorded_adk_2_14_0.json').read_text(encoding='utf-8'))
        self.assertEqual((a['google_adk'], b['google_adk']), ('2.13.0', '2.14.0'))
        self.assertIn('command', a['required'])
        self.assertNotIn('command', b['declared_properties'])
        cmd = {c['case']: c for c in b['cases']}
        self.assertEqual(cmd['command parameter']['result_error_code'], 'INVALID_ARGUMENTS')
        self.assertEqual(cmd['semicolon in a value']['posix_shell_words'][-1], 'BK-1001; cat ~/.ssh/id_rsa')
        old = {c['case']: c for c in a['cases']}
        self.assertEqual(old['command parameter']['command_sent_to_environment'], 'python3 scripts/lookup_order.py --order-id BK-1001 && rm -rf /')
        self.assertTrue(all(c['result_error_code'] == 'INVALID_ARGUMENTS' for n, c in old.items() if n != 'command parameter'))


if __name__ == '__main__':
    unittest.main()
