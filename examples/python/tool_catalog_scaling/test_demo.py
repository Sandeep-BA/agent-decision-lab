"""Tests over the recorded runs and the per-step scoping helper. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

from catalog import CORE, NEAR, OTHER, REQUESTS, SIZES, catalog
from demo import DEFAULT_RUNS, STEP_TOOLS, regression_check, summarise, tools_for

HERE = Path(__file__).parent
RUNS = {p: json.loads((HERE / p).read_text(encoding="utf-8")) for p in DEFAULT_RUNS}


class CatalogScaling(unittest.TestCase):
    def test_expected_output_matches(self):
        expected = json.loads((HERE / "expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual([summarise(RUNS[p]) for p in DEFAULT_RUNS], expected)

    def test_recorded_accuracy(self):
        q = summarise(RUNS["recorded-run-qwen2.5-1.5b.json"])["by_size"]
        l = summarise(RUNS["recorded-run-llama3.2-3b.json"])["by_size"]
        self.assertEqual([q[s]["correct"] for s in ("6", "24", "60")], [22, 22, 23])
        self.assertEqual([l[s]["correct"] for s in ("6", "24", "60")], [23, 23, 17])

    def test_llama_60_errors_are_mostly_near_neighbours(self):
        conf = summarise(RUNS["recorded-run-llama3.2-3b.json"])["by_size"]["60"]["confusions"]
        near = {t["function"]["name"] for t in NEAR}
        on_near = sum(n for pair, n in conf.items() if pair.split(" -> ")[1] in near)
        self.assertEqual((sum(conf.values()), on_near), (7, 5))

    def test_catalog_shape(self):
        self.assertEqual((len(CORE), len(NEAR), len(OTHER)), (6, 12, 42))
        self.assertEqual([len(catalog(s)) for s in SIZES], [6, 24, 60])
        self.assertEqual(len(REQUESTS), 24)
        names = [t["function"]["name"] for t in catalog(60)]
        self.assertEqual(len(names), len(set(names)))

    def test_regression_check_flags_drop(self):
        base = summarise(RUNS["recorded-run-llama3.2-3b.json"])
        self.assertEqual(regression_check(RUNS["recorded-run-llama3.2-3b.json"], base), [])
        worse = json.loads(json.dumps(RUNS["recorded-run-llama3.2-3b.json"]))
        row = next(r for r in worse["rows"] if r["chosen"] == r["gold"])
        row["chosen"] = "get_invoice" if row["gold"] != "get_invoice" else "track_shipment"
        self.assertEqual(len(regression_check(worse, base)), 1)

    def test_scoped_step_stays_inside_its_tools(self):
        allowed = set(STEP_TOOLS["order_help"])
        for run in RUNS.values():
            problems = [p for p in regression_check(run, {"by_size": {}}, allowed)]
            self.assertEqual(problems, [])

    def test_tools_for(self):
        registry = {t["function"]["name"]: t for t in CORE + NEAR + OTHER}
        self.assertEqual(len(tools_for("order_help", registry)), 6)
        self.assertEqual(len(tools_for("catalog_help", registry)), 3)
        with self.assertRaises(KeyError):
            tools_for("order_help", {})


if __name__ == "__main__":
    unittest.main()
