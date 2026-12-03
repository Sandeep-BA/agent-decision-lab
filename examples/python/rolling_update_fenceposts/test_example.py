"""Author: Sandeep Belgavi. Expected fenceposts (same values as the article table)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent


class Fenceposts(unittest.TestCase):
    def test_expected_file(self):
        self.assertEqual(example.summary(), json.loads((HERE / "expected.json").read_text(encoding="utf-8")))

    def test_default_percentages_by_replica_count(self):
        got = [(example.fenceposts(n)["surge"], example.fenceposts(n)["unavailable"]) for n in (1, 2, 3, 4, 10)]
        self.assertEqual(got, [(1, 0), (1, 0), (1, 0), (1, 1), (3, 2)])

    def test_article_services(self):
        rows = {r["service"]: r for r in example.summary()}
        self.assertTrue(rows["catalogue-search"]["surgeOnly"])
        self.assertEqual((rows["catalogue-search"]["maxPods"], rows["catalogue-search"]["minAvailable"]), (4, 3))
        self.assertEqual((rows["order-api"]["maxPods"], rows["order-api"]["minAvailable"]), (13, 8))
        hw = rows["helpdesk-worker"]
        self.assertEqual((hw["surge"], hw["unavailable"], hw["forced"], hw["minAvailable"]), (0, 1, True, 2))
        explicit = rows["helpdesk-explicit"]
        self.assertEqual((explicit["surge"], explicit["unavailable"], explicit["forced"]), (0, 1, False))

    def test_validation_rejects_literal_zeros_only(self):
        for s, u in ((0, 0), ("0%", "0%"), (0, "0%")):
            with self.assertRaises(ValueError):
                example.fenceposts(3, s, u)
        self.assertTrue(example.fenceposts(3, "0%", "25%")["forced"])

    def test_directions(self):
        self.assertEqual(example.resolve("25%", 10, round_up=True), 3)
        self.assertEqual(example.resolve("25%", 10, round_up=False), 2)


if __name__ == "__main__":
    unittest.main()
