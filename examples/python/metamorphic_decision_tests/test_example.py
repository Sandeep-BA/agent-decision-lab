"""Tests for the metamorphic decision tests. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
import metamorphic as m

HERE = Path(__file__).resolve().parent


def violated(flaws):
    return {rel for rel, v in m.run_relations(flaws).items() if v['violations']}


class MetamorphicTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_clean_extractor_violates_nothing(self):
        self.assertEqual(violated(()), set())

    def test_each_flaw_is_caught_by_at_least_one_relation(self):
        for flaw in m.FLAWS:
            self.assertTrue(violated((flaw,)), flaw)

    def test_which_relation_catches_which_flaw(self):
        self.assertEqual(violated(('thousands_separator',)), {'MR3 over threshold'})
        self.assertEqual(violated(('negated_damage',)), {'MR5 negation'})
        self.assertIn('MR2 irrelevant', violated(('last_number',)))
        self.assertIn('MR1 paraphrase', violated(('first_number_as_days',)))

    def test_a_consistent_misreading_passes_invariance_relations(self):
        r = m.run_relations(('negated_damage',))
        self.assertEqual((r['MR1 paraphrase']['violations'], r['MR2 irrelevant']['violations']), (0, 0))

    def test_relations_can_run_out_of_checks(self):
        self.assertEqual(m.run_relations(('first_number_as_days',))['MR3 over threshold']['checks'], 0)

    def test_policy_is_deterministic_at_the_threshold(self):
        base = {'days': 5, 'damaged_by_customer': False}
        self.assertEqual(m.policy(dict(base, amount=2000)), 'refund_full')
        self.assertEqual(m.policy(dict(base, amount=2001)), 'inspect')


if __name__ == '__main__':
    unittest.main()
