"""Checks of the two recorded runs; FastAPI is not needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).parent
OLD, NEW = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8"))["requests"] for v in ("0.169.1", "0.170.1"))


class HeadTest(unittest.TestCase):
    def test_head_runs_everything_the_get_runs(self):
        self.assertEqual((OLD["HEAD /cases"]["status"], OLD["HEAD /cases"]["ran"]), (405, []))
        self.assertEqual((NEW["HEAD /cases"]["status"], NEW["HEAD /cases"]["body_bytes"]), (200, 0))
        self.assertEqual(NEW["HEAD /cases"]["ran"], NEW["GET /cases"]["ran"])

    def test_one_time_link(self):
        self.assertEqual([[r["status"] for r in run["HEAD /links/once, then GET"]] for run in (OLD, NEW)], [[405, 200], [200, 410]])

    def test_rule_for_get_only(self):
        self.assertEqual(NEW["GET /private/cases/CASE-2001 without key"]["status"], 401)
        self.assertEqual([NEW[f"HEAD /private/cases/{c} without key"]["status"] for c in ("CASE-2001", "CASE-9999")], [200, 404])
        self.assertEqual(NEW["HEAD /private/cases/CASE-2001 without key"]["headers"]["content-length"], "70")

    def test_streams_are_not_read(self):
        self.assertEqual(NEW["HEAD /export"]["ran"], ["handler"])
        self.assertNotIn("content-length", NEW["HEAD /export"]["headers"])
        self.assertTrue(NEW["HEAD /slow"]["waited_for_the_handler"])

    def test_explicit_head_and_allow(self):
        self.assertEqual(NEW["HEAD /books"]["ran"], ["HEAD handler"])
        self.assertEqual((OLD["DELETE /cases"]["headers"]["allow"], NEW["DELETE /cases"]["headers"]["allow"]), ("GET", "GET, HEAD"))
        self.assertEqual(NEW["HEAD /orders"]["status"], 405)

    def test_reset_content(self):
        self.assertEqual([r["POST /form"]["headers"]["content-length"] for r in (OLD, NEW)], ["4", "0"])


if __name__ == "__main__":
    unittest.main()
