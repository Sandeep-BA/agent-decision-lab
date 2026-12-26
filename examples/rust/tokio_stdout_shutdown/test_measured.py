"""Check the two recorded runs; no compiler is needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class MeasuredTest(unittest.TestCase):
    def setUp(self):
        self.old, self.new = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("1.54.2", "1.55.0"))

    def complete(self, run):
        return {k: v["complete"] for k, v in run["slow_reader"].items()}

    def test_shutdown_before_exit(self):
        self.assertEqual(self.old["slow_reader"]["shutdown_exit"]["bytes_received"], [0, 0])
        self.assertEqual(self.old["slow_reader"]["shutdown_exit"]["reported"], {"ok": 10})
        self.assertLess(self.old["slow_reader"]["shutdown_exit"]["waited_ms"][1], 50)
        self.assertGreater(self.new["slow_reader"]["shutdown_exit"]["waited_ms"][0], 1000)

    def test_only_one_mode_changed(self):
        self.assertEqual(self.complete(self.old), {"shutdown_exit": 0, "flush_exit": 10, "drop_exit": 0, "shutdown_return": 10, "drop_return": 10})
        self.assertEqual(self.complete(self.new), {**self.complete(self.old), "shutdown_exit": 10})

    def test_closed_pipe_is_reported_by_the_new_version(self):
        self.assertEqual(self.old["closed_pipe"], {"shutdown_return": {"ok": 10}, "flush_exit": {"error BrokenPipe": 10}})
        self.assertEqual(self.new["closed_pipe"]["shutdown_return"], {"error BrokenPipe": 10})


if __name__ == "__main__":
    unittest.main()
