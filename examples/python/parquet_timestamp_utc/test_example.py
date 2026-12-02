"""Author: Sandeep Belgavi. Annotations and calendar days for the Parquet timestamp example."""
import datetime as dt
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
HAVE_DEPS = all(importlib.util.find_spec(m) for m in ("pyarrow", "duckdb", "pandas"))


class BusinessDay(unittest.TestCase):
    def test_kolkata_day_of_an_instant(self):
        utc = dt.datetime(2026, 11, 30, 18, 45, tzinfo=dt.timezone.utc)  # order 5102
        self.assertEqual(example.business_day(utc, example.KOLKATA), dt.date(2026, 12, 1))
        self.assertEqual(utc.date(), dt.date(2026, 11, 30))


@unittest.skipUnless(HAVE_DEPS, "pip install -r requirements.txt")
class Probe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            cls.out = example.probe(Path(d))

    def test_matches_recording(self):
        expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        if self.out["versions"] != expected["versions"]:
            self.skipTest(f"recorded with {expected['versions']}, running {self.out['versions']}")
        self.assertEqual(self.out, expected)

    def test_annotations(self):
        self.assertEqual(self.out["utc_adjusted"], {"placed_local": False, "placed_utc": True, "placed_kolkata": True})
        self.assertEqual(self.out["arrow_types"]["placed_kolkata"], "timestamp[us, tz=Asia/Kolkata]")
        self.assertEqual(self.out["duckdb_types"], ["TIMESTAMP", "TIMESTAMP WITH TIME ZONE", "TIMESTAMP WITH TIME ZONE"])

    def test_every_cell_of_the_date_table(self):
        d = self.out["dates_by_session"]
        for tz in example.SESSIONS:
            self.assertEqual([d[tz][o]["placed_local"] for o in ("5101", "5102", "5103")],
                             ["2026-11-30", "2026-12-01", "2026-12-01"], tz)
        want = {"UTC": ["2026-11-30", "2026-11-30", "2026-12-01"],
                "Asia/Kolkata": ["2026-11-30", "2026-12-01", "2026-12-01"],
                "America/New_York": ["2026-11-30", "2026-11-30", "2026-11-30"]}
        for tz, days in want.items():
            self.assertEqual([d[tz][o]["placed_utc"] for o in ("5101", "5102", "5103")], days, tz)

    def test_naive_utc_file_puts_5102_on_the_wrong_day(self):
        self.assertEqual(self.out["naive_utc_in_kolkata_session"]["5102"], ["2026-11-30 18:45:00", "2026-11-30"])
        self.assertEqual(self.out["business_day_kolkata"]["5102"], "2026-12-01")

    def test_annotation_check(self):
        self.assertEqual(self.out["check_documented_meaning"], [])
        self.assertEqual(self.out["check_naive_utc_file"], ["placed: documented as an instant but written without UTC adjustment"])


if __name__ == "__main__":
    unittest.main()
