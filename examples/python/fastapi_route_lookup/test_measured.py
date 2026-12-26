"""Check the recorded runs, and the answers of the installed FastAPI if there is one. Author: Sandeep Belgavi."""
import asyncio
import json
import unittest
from pathlib import Path

D = json.loads(Path(__file__).with_name("measured.json").read_text(encoding="utf-8"))
OLD, NEW = D["versions"]["0.168.4"]["timing"], D["versions"]["0.168.5"]["timing"]


class MeasuredTest(unittest.TestCase):
    def test_answers_did_not_change(self):
        self.assertTrue(D["answers_identical"])
        self.assertEqual(D["answers_compared"], 56)

    def test_ranges_do_not_overlap_for_late_and_missing_routes(self):
        for shape in OLD:
            for k in ("late", "missing", "missing_in_group"):
                self.assertLess(NEW[shape][k]["max_us"], OLD[shape][k]["min_us"], (shape, k))

    def test_installed_version_gives_the_recorded_answers(self):
        try:
            import probe
        except ImportError:
            self.skipTest("fastapi is not installed")
        shapes = {"flat": probe.flat_app, "grouped": probe.grouped_app, "unprefixed": probe.unprefixed_app, "dynamic": probe.dynamic_app}
        for shape, build in shapes.items():
            app = build()
            for method, path, *want in D["answers"][shape]:
                self.assertEqual(list(asyncio.run(probe.call(app, path, method))), want, (shape, method, path))


if __name__ == "__main__":
    unittest.main()
