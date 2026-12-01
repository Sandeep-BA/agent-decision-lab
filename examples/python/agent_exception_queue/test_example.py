"""Author: Sandeep Belgavi. Expected outcomes of the exception-queue model (same figures as the article and lab)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))["scenarios"]
KEYS = ("straight_through", "agent_calls", "auto_applied", "wrong_auto_applied", "backlog_end", "hours_to_clear", "rule_decisions_bypassed")


def m(name, **over):
    p = dict(FIX[name], **over)
    r = example.run(p)["metrics"]
    return tuple(r[k] for k in KEYS)


class ExceptionQueue(unittest.TestCase):
    def test_expected_file_matches_model(self):
        expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        for name, p in FIX.items():
            self.assertEqual(example.run(p)["metrics"], expected[name], name)

    def test_people_only_fall_behind(self):
        self.assertEqual(m("human_only"), (15360, 0, 0, 0, 400, 14, 0))

    def test_proposals_clear_the_queue_without_unreviewed_writes(self):
        self.assertEqual(m("agent_proposes"), (15360, 640, 0, 0, 0, 0, 0))

    def test_auto_apply_writes_wrong_changes_nobody_sees(self):
        self.assertEqual(m("agent_auto"), (15360, 640, 384, 16, 0, 0, 0))
        self.assertEqual(m("auto_everything_unreviewed")[3], 32)

    def test_agent_on_every_record_replaces_rule_decisions(self):
        self.assertEqual(m("agent_everything"), (0, 16000, 9600, 480, 5680, 64, 15360))

    def test_reject_spike_outruns_reviewers(self):
        self.assertEqual(m("reject_spike"), (14080, 1920, 0, 0, 1200, 14, 0))

    def test_agent_calls_equal_exceptions_when_rules_stay_in_front(self):
        for route in ("agent_proposes", "agent_auto"):
            for pct in (0, 4, 30):
                calls = example.run(dict(FIX["human_only"], route=route, rejectPct=pct))["metrics"]["agent_calls"]
                self.assertEqual(calls, 8 * (2000 * pct // 100))

    def test_invalid_inputs_are_rejected(self):
        for over in ({"route": "magic"}, {"volume": -1}, {"reviewMin": 7}, {"hours": 0}, {"reviewers": 1.5}):
            with self.assertRaises(ValueError):
                example.run(dict(FIX["human_only"], **over))


if __name__ == "__main__":
    unittest.main()
