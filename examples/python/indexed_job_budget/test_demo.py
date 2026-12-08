"""Tests for the Indexed Job retry-budget model. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from demo import index_ranges, run

HERE = Path(__file__).parent
DATA = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))


def case(name):
    c = next(c for c in DATA["cases"] if c["name"] == name)
    return run(c["spec"], DATA["scripts"][c["script"]])


class IndexedJobBudget(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        for name, want in expected.items():
            got = case(name)
            got.pop("trace")
            self.assertEqual(got, want, name)

    def test_global_limit_fails_on_seventh_failure(self):
        r = case("transient_global_default")
        self.assertEqual((r["status"], r["reason"], r["failed_pods"]), ("Failed", "BackoffLimitExceeded", 7))
        self.assertEqual(r["never_started"], 40)

    def test_per_index_completes_scattered_transients(self):
        r = case("transient_per_index_1")
        self.assertEqual((r["status"], r["completed_indexes"], r["pods_created"]), ("Complete", 100, 110))

    def test_per_index_names_the_bad_shard(self):
        r = case("bad_shard_per_index_2")
        self.assertEqual((r["reason"], r["failed_indexes"]), ("FailedIndexes", "42"))
        self.assertEqual(r["failed_pods"], 8)  # 5 transient + 3 for index 42 (limit 2 -> third failure)

    def test_max_failed_indexes_stops_systemic_failure(self):
        uncapped = case("broken_image_per_index_2")
        capped = case("broken_image_per_index_2_max_failed_5")
        self.assertEqual(uncapped["pods_created"], 300)
        self.assertLess(capped["pods_created"], uncapped["pods_created"])
        self.assertEqual(capped["reason"], "MaxFailedIndexesExceeded")

    def test_docs_example_shape(self):
        # Kubernetes docs example: 10 indexes, even ones fail, limit 1 -> 2 failed pods each.
        script = {str(i): ["always_fail"] for i in range(0, 10, 2)}
        r = run({"completions": 10, "parallelism": 10, "backoffLimitPerIndex": 1}, script)
        self.assertEqual(r["failed_indexes"], "0,2,4,6,8")
        self.assertEqual(r["failed_pods"], 10)
        self.assertEqual(r["completed_indexes"], 5)

    def test_default_backoff_limit_with_per_index_is_maxint(self):
        script = {str(i): ["always_fail"] for i in range(20)}
        r = run({"completions": 20, "parallelism": 20, "backoffLimitPerIndex": 0}, script)
        self.assertEqual(r["reason"], "FailedIndexes")  # never BackoffLimitExceeded

    def test_index_ranges(self):
        self.assertEqual(index_ranges([0, 1, 2, 3, 5, 7, 8]), "0-3,5,7-8")
        self.assertEqual(index_ranges([]), "")


if __name__ == "__main__":
    unittest.main()
