"""Checks of the two recorded runs; NumPy is not needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent
OLD, NEW = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("2.5.5", "2.6.0"))


def both(case):
    return [r["cases"][case].get("result", r["cases"][case].get("error")) for r in (OLD, NEW)]


class ResultsTest(unittest.TestCase):
    def test_missing_text(self):
        self.assertEqual(both("rows kept by status != closed"), [2, 3])
        self.assertEqual(both("rows kept by ~(status == closed)"), [3, 3])
        self.assertEqual(both("rows kept, missing excluded explicitly"), [2, 2])
        old, new = both("unique with counts")
        self.assertEqual((old[0]["values"], old[1]["values"]), (["open"], [4]))
        self.assertEqual((new[0]["values"], new[1]["values"]), (["open", "nan"], [2, 2]))

    def test_large_ids(self):
        old, new = both("intersect1d int64 uint64, different ids")
        self.assertEqual((old["values"], new["values"]), ([9007199254740992.0], []))
        self.assertEqual([r["values"] for r in both("digitize, falling large edges")], [[2, 2], [0, 1]])

    def test_silent_result_becomes_an_error(self):
        old, new = both("insert, negative index out of bounds and a good one")
        self.assertEqual((old["values"], new), ([0, 1, 80, 70, 2], "IndexError"))
        old, new = both("concatenate 300 to uint8, axis None")
        self.assertEqual((old["values"], new), ([1, 2, 44], "OverflowError"))

    def test_time_gaps(self):
        self.assertEqual(both("nansum with NaT"), ["NaT", "3 seconds"])

    def test_poisson_changes_only_for_very_large_lam(self):
        p, q = OLD["poisson 20000 draws"], NEW["poisson 20000 draws"]
        self.assertEqual([k for k in p if p[k] != q[k]], ["100000000000.0", "1000000000000.0", "1000000000000000.0"])
        self.assertEqual(OLD["cases"]["normal seed 7"], NEW["cases"]["normal seed 7"])


if __name__ == "__main__":
    unittest.main()
