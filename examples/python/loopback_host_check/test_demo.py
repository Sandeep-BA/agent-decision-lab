"""Parsed-host check against the recorded SDK behaviour. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
from loopback import allow_cleartext, prefix_check

REC = {r["version"]: r["results"] for r in json.loads(Path(__file__).with_name("recorded-output.json").read_text())}


class LoopbackTests(unittest.TestCase):
    def test_matches_2_17_column(self):
        for url, result in REC["2.17.0"].items():
            self.assertEqual(allow_cleartext(url), result == "accepted", url)

    def test_release_note_rows_changed(self):
        for url in ("http://localhost.example.com", "http://localhost@example.com"):
            self.assertEqual((REC["2.16.0"][url], REC["2.17.0"][url]), ("accepted", "rejected"))
        self.assertEqual((REC["2.16.0"]["http://user@localhost:8080"], REC["2.17.0"]["http://user@localhost:8080"]), ("rejected", "accepted"))

    def test_prefix_check_is_fooled(self):
        self.assertTrue(prefix_check("http://localhost@example.com"))
        self.assertFalse(allow_cleartext("http://localhost@example.com"))


if __name__ == "__main__":
    unittest.main()
