"""Author: Sandeep Belgavi. Expected outcomes of the read-skew model (same figures as the article and lab)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = example.load_fixtures()
OUTCOMES = ("mixedApplied", "staleApplied", "rejected", "gaveUp", "clean")


def m(name, **over):
    return example.run(dict(FIX[name], **over))["metrics"]


class ReadSkew(unittest.TestCase):
    def test_expected_file_matches_model(self):
        expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        self.assertEqual(example.summary(), expected)

    def test_article_table(self):
        # (mixed plans, stale writes applied, writes rejected, tool reads)
        rows = {
            "separate": (16, 40, 0, 600),
            "separate_version": (16, 0, 56, 600),
            "validate": (0, 41, 0, 651),
            "snapshot": (0, 56, 0, 600),
            "snapcheck": (0, 0, 56, 600),
        }
        for name, want in rows.items():
            r = m(name)
            self.assertEqual((r["mixedPlans"], r["staleApplied"], r["rejected"], r["toolReads"]), want, name)

    def test_busy_validation_exhausts_rereads(self):
        self.assertEqual(m("busy")["gaveUp"], 151)

    def test_slow_tools_widen_the_read_window(self):
        self.assertEqual(m("slowtools")["mixedPlans"], 120)

    def test_every_case_has_exactly_one_outcome(self):
        for name in FIX:
            for over in ({}, {"commitCheck": "version"}, {"rate": 30}, {"gap": 0}):
                r = m(name, **over)
                self.assertEqual(sum(r[k] for k in OUTCOMES), FIX[name]["cases"], (name, over))

    def test_snapshot_never_mixes(self):
        for rate in (1, 6, 60, 300):
            self.assertEqual(m("snapshot", rate=rate)["mixedPlans"], 0)

    def test_version_check_prevents_every_unsafe_write(self):
        for name in FIX:
            r = m(name, commitCheck="version")
            self.assertEqual((r["staleApplied"], r["mixedApplied"]), (0, 0), name)

    def test_zero_gap_cannot_mix(self):
        self.assertEqual(m("separate", tools=2, gap=0)["mixedPlans"], 0)

    def test_invalid_inputs_are_rejected(self):
        for bad in ({"mode": "magic"}, {"commitCheck": "maybe"}, {"tools": 1}, {"tools": 7}, {"cases": 0},
                    {"rate": 0}, {"gap": -1}, {"retries": 6}, {"think": 1.5}, {"cases": True}):
            with self.assertRaises(ValueError, msg=bad):
                m("separate", **bad)


if __name__ == "__main__":
    unittest.main()
