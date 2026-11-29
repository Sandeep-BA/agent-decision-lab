"""Author: Sandeep Belgavi. Tests for the open-file limit planner."""
import json
import unittest
from pathlib import Path

from example import parse_limit_nofile, parse_proc_limits, plan

CASES = json.loads(Path(__file__).with_name('cases.json').read_text(encoding='utf-8'))
PROC = """Limit                     Soft Limit           Hard Limit           Units
Max processes             63345                63345                processes
Max open files            1024                 524288               files
Max locked memory         8388608              8388608              bytes
"""


def run(name):
    c = CASES[name]
    return plan(c.get('unit'), c['runtime'], c['budget'], c.get('max_fd_limit', True))


class NofileTest(unittest.TestCase):
    def test_unit_syntax(self):
        self.assertEqual(parse_limit_nofile(None), (1024, 524288))
        self.assertEqual(parse_limit_nofile('LimitNOFILE=8192'), (8192, 8192))
        self.assertEqual(parse_limit_nofile('LimitNOFILE=1024:4096'), (1024, 4096))
        for bad in ('LimitNOFILE=4096:1024', 'LimitNOFILE=lots', 'NOFILE=10'):
            with self.assertRaises(ValueError):
                parse_limit_nofile(bad)

    def test_proc_limits(self):
        self.assertEqual(parse_proc_limits(PROC), (1024, 524288))
        with self.assertRaises(ValueError):
            parse_proc_limits('Max processes 1 1 processes')

    def test_python_keeps_the_soft_limit(self):
        r = run('python_api_default_unit')
        self.assertEqual((r['effective_soft'], r['headroom'], r['verdict']), (1024, 124, 'too tight'))
        self.assertEqual(run('python_api_raised_unit')['verdict'], 'ok')

    def test_jvm_raises_unless_maxfdlimit_is_off(self):
        self.assertEqual(run('java_default_unit')['effective_soft'], 524288)
        self.assertEqual(run('java_maxfdlimit_off')['effective_soft'], 1024)

    def test_go_and_node_stop_at_the_hard_limit(self):
        self.assertEqual(run('go_soft_hard_split')['effective_soft'], 4096)
        self.assertEqual(run('node_tight')['verdict'], 'too tight')

    def test_budget_over_limit(self):
        r = plan('LimitNOFILE=1024', 'python', {'sockets': 1100})
        self.assertEqual(r['verdict'], 'will hit EMFILE')

    def test_expected(self):
        expected = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        for name in CASES:
            self.assertEqual(run(name), expected[name])


if __name__ == '__main__':
    unittest.main()
