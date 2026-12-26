"""Tests for the heuristic freshness companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

import freshness as f

HERE = Path(__file__).resolve().parent


class FreshnessTest(unittest.TestCase):
    def test_last_modified_alone_gives_a_lifetime(self):
        self.assertEqual(f.simulate()["lifetime"], 60)
        r = f.simulate(file_age=86400)
        self.assertEqual((r["full"], r["reused"], r["stale"]), (1, 7, 6))

    def test_etag_alone_is_always_checked(self):
        r = f.simulate(validator="etag")
        self.assertEqual((r["reused"], r["not_modified"], r["stale"]), (0, 6, 0))

    def test_private_does_not_switch_the_heuristic_off(self):
        self.assertEqual(f.simulate("private", file_age=86400)["stale"], 6)

    def test_no_cache_and_no_store_never_show_an_old_version(self):
        for d in ("no_cache", "no_store", "max_age_0"):
            for v in f.VALIDATORS:
                self.assertEqual(f.simulate(d, v, 86400)["stale"], 0)

    def test_every_request_is_counted_once(self):
        for p, r in f.vectors():
            self.assertEqual(sum(r[2:5]), 8, p)

    def test_model_agrees_with_the_recorded_chrome_run(self):
        rec = json.loads((HERE / "measured_chrome.json").read_text(encoding="utf-8"))
        names = {"lm100day": ("none", "last_modified"), "none": ("none", "none"), "etagonly": ("none", "etag"), "lm_nocache": ("no_cache", "last_modified"),
                 "lm_nostore": ("no_store", "last_modified"), "lm_maxage0": ("max_age_0", "last_modified"), "lm_private": ("private", "last_modified")}
        for name, (d, v) in names.items():
            life = f.lifetime(d, v, 8640000 // 10, 60, 10)[0]
            self.assertEqual(rec["immediate"][name]["hits"] == 1, life > 0, name)
        for name, age in (("w50", 50), ("w100", 100), ("w200", 200)):
            self.assertLess(abs(float(rec["window"][name]) - f.lifetime("none", "last_modified", age, 60, 10)[0]), 1.5)

    def test_invalid_settings_are_refused(self):
        for bad in ({"directive": "x"}, {"validator": "x"}, {"interval": 4}, {"percent": 51}, {"file_age": -1}):
            with self.assertRaises(ValueError):
                f.simulate(**bad)

    def test_vectors_are_current(self):
        self.assertEqual(json.loads((HERE / "vectors.json").read_text(encoding="utf-8")), json.loads(json.dumps(f.vectors())))


if __name__ == "__main__":
    unittest.main()
