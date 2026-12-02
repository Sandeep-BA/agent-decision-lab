"""Author: Sandeep Belgavi. Longest-prefix credential selection and the recorded uv runs."""
import json
import os
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
EXPECTED = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
WHEEL = example.WHEEL_NAME


class ExpectedCredential(unittest.TestCase):
    S = example.SCOPES

    def test_parent_index_pages(self):
        self.assertEqual(example.expected_credential("/team/shelfnote/", self.S), "team")

    def test_child_index_and_both_download_layouts(self):
        for path in ("/team/private/simple/shelfnote/", "/team/private/simple/shelfnote/" + WHEEL, "/team/private/files/" + WHEEL):
            self.assertEqual(example.expected_credential(path, self.S), "private", path)

    def test_prefix_must_end_at_a_segment(self):
        self.assertEqual(example.expected_credential("/team/privateer/x", self.S), "team")
        self.assertIsNone(example.expected_credential("/teams/x", self.S))

    def test_shortest_match_would_pick_the_parent(self):
        # The pre-0.13.11 behaviour this example demonstrates: first (shortest) match wins.
        first = next(u for p, u in sorted(self.S.items(), key=lambda kv: len(kv[0])) if ("/team/private/files/" + WHEEL).startswith(p + "/"))
        self.assertEqual(first, "team")


class RecordedRuns(unittest.TestCase):
    def test_every_request_and_exit_status(self):
        for layout in example.LAYOUTS:
            old, new = EXPECTED[f"0.13.10 wheel under {layout}"], EXPECTED[f"0.13.11 wheel under {layout}"]
            self.assertEqual((old["exit"], old["resolved"]), (2, []), layout)
            self.assertEqual((new["exit"], new["resolved"]), (0, ["shelfnote==0.1.0"]), layout)
            self.assertEqual(old["requests"][-1], {"path": layout + WHEEL, "user_sent": "team", "status": 401})
            for run in (old, new):
                self.assertEqual(run["requests"][:2], [
                    {"path": "/team/shelfnote/", "user_sent": "team", "status": 200},
                    {"path": "/team/private/simple/shelfnote/", "user_sent": "private", "status": 200}])
            self.assertTrue(all(r["user_sent"] == "private" and r["status"] == 200 for r in new["requests"][2:]))

    def test_server_expectation_matches_helper(self):
        for run in EXPECTED.values():
            for r in run["requests"]:
                good = r["user_sent"] == example.expected_credential(r["path"], example.SCOPES)
                self.assertEqual(r["status"] == 200, good, r)


@unittest.skipUnless(os.environ.get("RUN_UV") == "1", "set RUN_UV=1 to download uv 0.13.10 and 0.13.11 and run the probe")
class LiveRun(unittest.TestCase):
    def test_live_matches_recording(self):
        self.assertEqual(example.probe(), EXPECTED)


if __name__ == "__main__":
    unittest.main()
