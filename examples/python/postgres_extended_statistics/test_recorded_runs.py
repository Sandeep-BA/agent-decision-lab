"""Checks the recorded PostgreSQL 18.4 runs against the table's shape. Author: Sandeep Belgavi.
Runs without a database: python -m unittest test_recorded_runs.py"""
import glob, json, unittest

ROWS, GENRES, SUBGENRES = 200_000, 20, 200
RUNS = [json.load(open(f)) for f in sorted(glob.glob("probe_output_postgresql_18.4_run*.json"))]


def independence_estimate():
    """What the planner computes from single-column statistics alone."""
    return ROWS * (1 / GENRES) * (1 / SUBGENRES)


class RecordedRuns(unittest.TestCase):
    def test_three_runs_recorded(self):
        self.assertEqual(len(RUNS), 3)

    def test_baseline_is_the_independence_estimate(self):
        self.assertEqual(independence_estimate(), 50)
        for r in RUNS:
            base = r["no_extended_stats"]
            self.assertAlmostEqual(base["match"]["book_orders_est"], 50, delta=5)
            self.assertEqual(base["match"]["book_orders_actual"], 1000)
            self.assertEqual(base["mismatch"]["book_orders_actual"], 0)
            self.assertEqual(base["groupby"]["top_est_rows"], GENRES * SUBGENRES)
            self.assertEqual(base["groupby"]["top_actual_rows"], 200)

    def test_dependencies_assume_compatible_values(self):
        for r in RUNS:
            dep = r["dependencies"]
            self.assertAlmostEqual(dep["match"]["book_orders_est"], 1000, delta=20)
            # the impossible pair gets the same high estimate
            self.assertEqual(dep["mismatch"]["book_orders_est"], dep["match"]["book_orders_est"])
            self.assertEqual(r["dependencies_values"], '{"3 => 2": 1.000000}')

    def test_ndistinct_fixes_only_group_by(self):
        for r in RUNS:
            nd = r["ndistinct"]
            self.assertEqual(nd["groupby"]["top_est_rows"], 200)
            self.assertLess(nd["match"]["book_orders_est"], 100)

    def test_mcv_target_100_is_sample_dependent(self):
        matches = [r["mcv"]["match"]["book_orders_est"] for r in RUNS]
        self.assertTrue(any(m > 900 for m in matches))
        self.assertTrue(any(m < 100 for m in matches))  # pair left out of the 100-item list

    def test_mcv_target_200_holds_every_pair(self):
        for r in RUNS:
            m = r["mcv_target_200"]
            self.assertAlmostEqual(m["match"]["book_orders_est"], 1000, delta=50)
            self.assertEqual(m["mismatch"]["book_orders_est"], 1)


if __name__ == "__main__":
    unittest.main()
