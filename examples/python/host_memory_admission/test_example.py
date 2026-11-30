"""Tests for host_memory_admission. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

HOST, RES, CMDS = ex.load()
K = ('oom_kills_host', 'failed', 'peak_mib', 'wait_s', 'makespan_s')


def run(*a, **k):
    m, _ = ex.simulate(*a, **k)
    return tuple(m[x] for x in K)


class T(unittest.TestCase):
    def test_table(self):
        self.assertEqual(run('none', HOST, RES, CMDS), (9, 3, 11000, 0, 38))
        self.assertEqual(run('cap', HOST, RES, CMDS, cap=2), (0, 0, 5800, 722, 140))
        self.assertEqual(run('cap', HOST, RES, CMDS, cap=4), (1, 0, 9000, 173, 105))
        self.assertEqual(run('budget', HOST, RES, CMDS), (2, 0, 9100, 148, 106))
        self.assertEqual(run('budget', HOST, RES, CMDS, limit_factor=1.5, correct=True), (0, 0, 7360, 203, 88))

    def test_only_the_underestimated_command_hits_its_limit(self):
        _, log = ex.simulate('budget', HOST, RES, CMDS, limit_factor=1.5, correct=True)
        killed = [e for e in log if e[1] == 'killed by own limit']
        self.assertEqual([(e[3], e[4]) for e in killed], [('build search index', 'peak 3200 > limit 2250')])

    def test_accurate_estimates_need_no_limit(self):
        exact = [dict(c, estimate=c['peak']) for c in CMDS]
        self.assertEqual(run('budget', HOST, RES, exact)[0], 0)

    def test_every_command_completes_or_gives_up(self):
        for args in [('none',), ('cap',), ('budget',)]:
            m, _ = ex.simulate(args[0], HOST, RES, CMDS)
            self.assertEqual(m['completed'] + m['failed'], len(CMDS))

    def test_expected_json(self):
        self.assertEqual(ex.summary(), json.loads((Path(__file__).parent / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
