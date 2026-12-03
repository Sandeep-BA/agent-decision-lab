"""Author: Sandeep Belgavi. Expected outcomes of the shared-budget model (same figures as the article and lab)."""
import json
import sqlite3
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = example.load_fixtures()
KEYS = ("approved", "approvedAmount", "overspend", "rejected", "falseRejects", "sharedOps", "peakSharedPerSecond", "stranded")


def m(name, **over):
    return example.run(dict(FIX[name], **over))["metrics"]


class SharedBudget(unittest.TestCase):
    def test_expected_file_matches_model(self):
        self.assertEqual(example.summary(), json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_article_table(self):
        rows = {
            "checkthenact": (298, 6131, 131, 102, 0, 400, 10, 0),
            "central": (296, 6000, 0, 104, 0, 400, 10, 0),
            "escrow": (305, 5984, 0, 95, 79, 110, 9, 16),
            "rebalance": (296, 6000, 0, 104, 0, 213, 18, 0),
            "fullsplit": (294, 5908, 0, 106, 106, 106, 7, 92),
            "busy": (366, 7494, 1494, 34, 0, 400, 59, 0),
        }
        for name, want in rows.items():
            self.assertEqual(tuple(m(name)[k] for k in KEYS), want, name)

    def test_only_check_then_act_overspends(self):
        for name in FIX:
            for over in ({}, {"workers": 1}, {"workers": 32}, {"gapMs": 5}, {"meanAmount": 200}, {"initialPct": 0}, {"refill": 1}):
                r = example.run(dict(FIX[name], **over))
                mm = r["metrics"]
                self.assertEqual(mm["approved"] + mm["rejected"], r["inputs"]["requests"])
                if r["inputs"]["strategy"] != "checkthenact":
                    self.assertEqual(mm["overspend"], 0, (name, over))
                    self.assertLessEqual(mm["approvedAmount"], r["inputs"]["budget"])
                if r["inputs"]["strategy"] in ("central", "rebalance"):
                    self.assertEqual(mm["falseRejects"], 0, (name, over))

    def test_race_window_is_the_read_to_write_gap(self):
        self.assertEqual(m("checkthenact", thinkMs=0)["overspend"], 0)

    def test_invalid_inputs_rejected(self):
        for bad in ({"strategy": "magic"}, {"requests": 0}, {"budget": 99}, {"workers": 33}, {"thinkMs": -1}, {"requests": 1.5}):
            with self.assertRaises(ValueError):
                example.run(dict(FIX["escrow"], **bad))

    def test_reservation_tool(self):
        db = sqlite3.connect(":memory:")
        example.setup(db, "2026-12-03", 50)
        got = [example.reserve(db, "2026-12-03", c, 20) for c in ("CASE-6001", "CASE-6002", "CASE-6001", "CASE-6003")]
        self.assertEqual(got, ["granted", "granted", "already granted", "refused: budget exhausted"])
        self.assertEqual(db.execute("SELECT remaining FROM pool").fetchone()[0], 10)


if __name__ == "__main__":
    unittest.main()
