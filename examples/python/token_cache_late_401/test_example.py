"""Author: Sandeep Belgavi. Model expectations, the recorded SDK runs, and a live run against the installed SDK."""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

import model

HERE = Path(__file__).parent


def recorded(v):
    return json.loads((HERE / f"recorded-anthropic-{v}.json").read_text(encoding="utf-8"))


class ModelExpectations(unittest.TestCase):
    def test_three_late_401s_with_a_rotating_issuer(self):
        self.assertEqual(model.run("2.14.0"), {"refreshes": 4, "failed_to_caller": 2, "succeeded": 1, "fresh_tokens_revoked": 3, "followups_ok": 2})
        self.assertEqual(model.run("2.15.0"), {"refreshes": 1, "failed_to_caller": 0, "succeeded": 3, "fresh_tokens_revoked": 0, "followups_ok": 2})

    def test_measured_two_request_case(self):
        self.assertEqual(model.run("2.14.0", inflight=2, gap=600, rtt=50)["refreshes"], 2)
        self.assertEqual(model.run("2.15.0", inflight=2, gap=600, rtt=50)["refreshes"], 1)

    def test_max_retries_zero(self):
        self.assertEqual(model.run("2.14.0", inflight=1, retries=0)["followups_ok"], 0)
        self.assertEqual(model.run("2.15.0", inflight=1, retries=0)["followups_ok"], 2)

    def test_compare_first_refreshes_once_per_revocation(self):
        for n in (1, 2, 5, 10):
            for gap in (0, 50, 500):
                for rtt in (10, 300, 2000):
                    self.assertEqual(model.run("2.15.0", inflight=n, gap=gap, rtt=rtt)["refreshes"], 1)


class RecordedSdkRuns(unittest.TestCase):
    def test_late_401(self):
        self.assertEqual(recorded("2.14.0")["late_401"]["provider_calls"], 3)
        self.assertEqual(recorded("2.15.0")["late_401"]["provider_calls"], 2)

    def test_no_retry(self):
        self.assertEqual(recorded("2.14.0")["no_retry"]["third"], 401)
        self.assertEqual(recorded("2.15.0")["no_retry"]["third"], 200)


@unittest.skipIf(importlib.util.find_spec("anthropic") is None, "pip install -r requirements.txt for the live SDK run")
class LiveSdkRun(unittest.TestCase):
    def test_installed_sdk_matches_its_recording(self):
        out = json.loads(subprocess.run([sys.executable, str(HERE / "probe_sdk.py")], capture_output=True, text=True, check=True, timeout=120).stdout)
        rec = recorded(out["anthropic"]) if (HERE / f"recorded-anthropic-{out['anthropic']}.json").exists() else recorded("2.15.0")
        self.assertEqual(out["late_401"]["provider_calls"], rec["late_401"]["provider_calls"])
        self.assertEqual(out["no_retry"]["third"], rec["no_retry"]["third"])


if __name__ == "__main__":
    unittest.main()
