"""Tests for the undo companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import undo as u


class UndoTest(unittest.TestCase):
    def rows(self, strategy):
        return [(x, u.run(**x)) for x in u.settings() if x["strategy"] == strategy]

    def test_every_strategy_is_right_when_nobody_edited_since(self):
        for s in u.STRATEGIES:
            r = u.run(strategy=s)
            self.assertEqual((r["final"], r["wrong"], r["asked"]), (u.BEFORE, 0, 0), s)

    def test_whole_record_restore_loses_a_field_the_agent_never_touched(self):
        r = u.run(owner="jenya", strategy="restore_record")
        self.assertEqual((r["current"]["owner"], r["final"]["owner"], r["verdict"]["owner"]), ("Jenya", "Geetha", "wrong"))
        self.assertEqual(u.run(owner="jenya", strategy="restore_fields")["wrong"], 0)

    def test_inverse_is_right_for_added_and_wrong_for_set_amounts(self):
        self.assertEqual(u.run(amount="add5", strategy="inverse")["final"]["amount"], 25)
        self.assertEqual(u.run(amount="set50", strategy="inverse")["final"]["amount"], 40)

    def test_value_check_misses_a_confirmation_and_version_check_does_not(self):
        self.assertEqual(u.run(priority="confirm", strategy="value_check")["verdict"]["priority"], "wrong")
        self.assertEqual(u.run(priority="confirm", strategy="version_check")["verdict"]["priority"], "asked")
        wrong = [x for x, r in self.rows("value_check") if r["wrong"]]
        self.assertTrue(all(x["priority"] == "confirm" for x in wrong))

    def test_summary(self):
        got = {s: (r["with a wrong field"], r["wrong fields"], r["questions"]) for s, r in u.summary().items()}
        self.assertEqual(got, {"restore_record": (52, 117, 0), "restore_fields": (50, 90, 0), "inverse": (42, 54, 0),
                               "value_check": (18, 18, 90), "version_check": (0, 0, 108), "replay": (0, 0, 0)})

    def test_invalid_settings(self):
        for bad in ({"amount": "x"}, {"strategy": "x"}, {"owner": "Dinky"}):
            self.assertRaises(ValueError, u.run, **bad)

    def test_vectors_are_current(self):
        vec = json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8"))
        self.assertEqual(len(vec), 324)
        for x, final, verdict in vec:
            r = u.run(**x)
            self.assertEqual(([r["final"][f] for f in u.FIELDS], [r["verdict"][f] for f in u.FIELDS]), (final, verdict))


if __name__ == "__main__":
    unittest.main()
