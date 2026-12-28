"""Tests read the recorded run; the packages are not needed. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

DOC = json.loads((Path(__file__).parent / "measured_0.169.1.json").read_text(encoding="utf-8"))
CLIENT, HTTP, AUTH = DOC["client, no auth configured"], DOC["http, no auth configured"], DOC["http, auth configured"]


class BoundaryTest(unittest.TestCase):
    def test_the_global_dependency_protects_routes_but_not_tools(self):
        self.assertEqual((HTTP["GET /stock without key"], HTTP["GET /stock with key"]), (401, 200))
        self.assertEqual((HTTP["POST /mcp localhost"], CLIENT["get_stock without a key"]), (200, 5))

    def test_a_verifier_closes_the_mcp_path(self):
        self.assertEqual((AUTH["POST /mcp localhost"], DOC["client with token"]), (401, 5))

    def test_middleware_sees_mcp_requests(self):
        self.assertIn(["POST", "/mcp", 200], DOC["middleware saw"])

    def test_a_fastapi_only_dependency_becomes_an_argument(self):
        self.assertEqual(CLIENT["tools"]["close_case_fastapi_depends"], ["case", "user"])
        self.assertEqual(CLIENT["fastapi depends, user sent"]["text"], "CASE-7 closed by Hansini")
        self.assertEqual(CLIENT["tools"]["close_case_mcp_depends"], ["case"])
        self.assertTrue(CLIENT["both depends, user sent"]["error"])

    def test_host_origin_and_masked_errors(self):
        self.assertEqual((HTTP["POST /mcp other host"], HTTP["POST /mcp other origin"]), (421, 403))
        self.assertNotIn("stock.db", CLIENT["broken"]["text"])


if __name__ == "__main__":
    unittest.main()
