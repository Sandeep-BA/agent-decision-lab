"""Tests for the kubelet check-order model. Author: Sandeep Belgavi."""
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import eviction_checks as e

Mi, Gi = e.Mi, e.Gi


class EvictionCheckTests(unittest.TestCase):
    def test_recorded_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            e.main()
        expected = json.loads(Path(__file__).with_name("expected_output.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(buf.getvalue()), expected)

    def test_emptydir_check_runs_first(self):
        # Over its sizeLimit and over the pod total at once: the emptyDir message wins.
        r = e.first_eviction(e.export_pod(1500 * Mi, 1100 * Mi, 200 * Mi, 200 * Mi))
        self.assertEqual(r["check"], "emptyDir")

    def test_pod_total_is_the_sum_of_container_limits(self):
        r = e.first_eviction(e.export_pod(900 * Mi, 1100 * Mi, 200 * Mi, 200 * Mi))
        self.assertEqual((r["check"], r["limit"]), ("pod_total", 2304 * Mi))
        self.assertIn("2304Mi", r["message"])

    def test_memory_backed_volume_is_not_disk(self):
        pod = e.export_pod(0, 100 * Mi, 10 * Mi, 10 * Mi)
        pod["volumes"].append({"name": "cache", "medium": "Memory", "size_limit": 64 * Mi, "used": 5 * Gi})
        self.assertIsNone(e.first_eviction(pod)["check"])

    def test_no_limits_no_pod_check(self):
        pod = e.export_pod(500 * Mi, 5 * Gi, 0, 0)
        for c in pod["containers"]:
            c["limit"] = None
        self.assertIsNone(e.first_eviction(pod)["check"])

    def test_every_eviction_has_one_second_grace(self):
        for name, pod in e.SNAPSHOTS.items():
            r = e.first_eviction(pod)
            if r["check"]:
                self.assertEqual(r["grace_seconds"], 1, name)


if __name__ == "__main__":
    unittest.main()
