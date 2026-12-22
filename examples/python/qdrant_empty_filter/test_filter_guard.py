"""Tests for the delete-filter guard. Author: Sandeep Belgavi."""
import itertools
import os
import unittest

from filter_guard import CATEGORY, FILTERS, call, count, guarded_delete, matches_all, probe, seed

URLS = [u for u in os.environ.get("QDRANT_URLS", "").split(",") if u]


def holds(f: dict, point: dict) -> bool:
    """A direct reading of the filter rules for one point, used to check the guard."""
    def cond(c):
        if c.keys() & {"must", "should", "must_not", "min_should"} or not c:
            return holds(c, point)
        if "has_id" in c:
            return point["id"] in c["has_id"]
        m = c["match"]
        return point[c["key"]] in m["any"] if "any" in m else point[c["key"]] == m["value"]
    ms = f.get("min_should")
    return (all(map(cond, f.get("must", []))) and not any(map(cond, f.get("must_not", [])))
            and (not f.get("should") or any(map(cond, f["should"])))
            and (ms is None or sum(map(cond, ms["conditions"])) >= ms["min_count"]))


class GuardTests(unittest.TestCase):
    def test_table(self):
        self.assertEqual([matches_all(f) for f in FILTERS.values()], [True, True, True, True, True, True, False, False])

    def test_no_match_all_filter_is_missed(self):
        # Every filter built from these parts; the points include one that no value condition matches.
        leaf = [CATEGORY, {"key": "category", "match": {"any": []}}, {"has_id": []}, {}, {"must": []},
                {"min_should": {"conditions": [], "min_count": 0}}]
        points = [{"id": 1, "category": "returns"}, {"id": 2, "category": "none of these"}]
        n = 0
        for a, b in itertools.product([None, *leaf], repeat=2):
            for left, right in itertools.product(("must", "must_not", "should"), repeat=2):
                f = {}
                for key, c in ((left, a), (right, b)):
                    if c is not None:
                        f.setdefault(key, []).append(c)
                n += 1
                everything = all(holds(f, p) for p in points)
                if matches_all(f):
                    self.assertTrue(everything, f)
                if everything and str(f).count("category") - str(f).count("'any'") < 2:
                    self.assertTrue(matches_all(f), f)
        self.assertEqual(n, 441)

    @unittest.skipUnless(URLS, "set QDRANT_URLS to run against live servers")
    def test_live_servers(self):
        for base in URLS:
            version = tuple(int(x) for x in call(base, "GET", "/")[1]["version"].split("."))
            rows = probe(base)
            for label, r in rows.items():
                self.assertEqual(r["left"], r["batch_left"], label)
                if r["delete"] == 200:
                    self.assertEqual(r["left"] == 0, r["guard"], (version, label))
            self.assertEqual(rows["min_should, no conditions, count 0"]["delete"], 422 if version >= (1, 21, 0) else 200)
            self.assertEqual(rows["empty filter object"]["left"], 0)

    @unittest.skipUnless(URLS, "set QDRANT_URLS to run against live servers")
    def test_guarded_delete(self):
        for base in URLS:
            seed(base, "guard_demo")
            with self.assertRaisesRegex(ValueError, "matches every point"):
                guarded_delete(base, "guard_demo", {}, 5)
            with self.assertRaisesRegex(ValueError, "2 points match, at most 1"):
                guarded_delete(base, "guard_demo", {"must": [CATEGORY]}, 1)
            self.assertEqual(guarded_delete(base, "guard_demo", {"must": [CATEGORY]}, 2), 2)
            self.assertEqual(count(base, "guard_demo"), 8)
            call(base, "DELETE", "/collections/guard_demo")


if __name__ == "__main__":
    unittest.main()
