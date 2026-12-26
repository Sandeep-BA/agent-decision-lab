"""Tests for the guard verdict companion. Author: Sandeep Belgavi."""
import itertools
import unittest

import combine as c


class CombineTest(unittest.TestCase):
    def test_typed_rule_on_the_scenarios(self):
        got = {k: c.combine(v)[0] for k, v in c.SCENARIOS.items()}
        self.assertEqual(list(got.values()), ["run", "block", "retry_later", "run", "ask_person", "run", "ask_person", "retry_later"])

    def test_typed_rule_runs_only_with_a_required_allow_and_no_gap(self):
        for v in itertools.product(c.VERDICTS, repeat=4):
            if c.combine(v)[0] == "run":
                self.assertIn("allow", v[:3])
                self.assertTrue(set(v[:3]) <= {"allow", "not_applicable"})
                self.assertFalse(set(v) & {"deny", "abstain"})

    def test_a_deny_wins_over_a_timeout(self):
        self.assertEqual(c.combine(("deny", "timeout", "allow", "allow"))[0], "block")

    def test_guard_order_does_not_change_the_decision(self):
        for v in itertools.product(c.VERDICTS, repeat=4):
            pairs = list(zip(c.GUARDS, v))[::-1]
            self.assertEqual(c.combine(v)[0], c.combine([x for _, x in pairs], guards=[g for g, _ in pairs])[0])

    def test_survey_of_1296_combinations(self):
        total, table = c.survey()
        self.assertEqual(total, 1296)
        self.assertEqual({k: v["run"] for k, v in table.items()}, {"any_allow": 671, "no_deny": 625, "all_allow": 1, "typed": 28})
        self.assertEqual(table["any_allow"]["run with a deny"], 302)
        self.assertEqual(table["no_deny"]["run with a silent required guard"], 490)

    def test_unknown_verdicts_are_refused(self):
        with self.assertRaises(ValueError):
            c.combine(("allow", "allow", "allow", "maybe"))
        with self.assertRaises(ValueError):
            c.combine(("allow",))


if __name__ == "__main__":
    unittest.main()
