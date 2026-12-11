"""Tests for the digest-at-EOF example. Author: Sandeep Belgavi."""
import json, pathlib, unittest
import digest_eof as m

class Tests(unittest.TestCase):
    def setUp(self):
        self.r = m.report()
    def test_expected_output(self):
        self.assertEqual(json.loads(json.dumps(self.r)), json.loads(pathlib.Path(__file__).with_name("expected_output.json").read_text()))
    def test_tampered_layer_extracts_without_drain(self):
        x = self.r["tampered, drain=False"]
        self.assertEqual(x["status"], "extracted"); self.assertIsNone(x["verified"])
        self.assertEqual(x["files"]["catalog/prices.json"], '{"BK-2207": 045}\n')
        self.assertLess(x["bytes_read"], x["layer_bytes"])
    def test_drain_detects_tampering(self):
        x = self.r["tampered, drain=True"]
        self.assertFalse(x["verified"]); self.assertTrue(x["status"].startswith("failed"))
    def test_drain_still_left_extracted_files(self):
        self.assertIn("catalog/prices.json", self.r["tampered, drain=True"]["files"])
    def test_matching_layer_verifies_when_drained(self):
        self.assertTrue(self.r["matching, drain=True"]["verified"])

if __name__ == "__main__":
    unittest.main()
