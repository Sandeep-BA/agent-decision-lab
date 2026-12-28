"""Tests for the plus sign companion. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode

import plus as p


class PlusTest(unittest.TestCase):
    def test_pasted_offset_loses_its_plus(self):
        self.assertEqual(p.run()["read"], "2026-12-28T10:00:00 05:30")
        self.assertTrue(p.run(writer="percent")["same"])

    def test_form_writer_needs_a_form_reader(self):
        self.assertEqual(p.run("title", "form", "none", "percent")["read"], "C+++basics")
        self.assertTrue(p.run("title", "form", "none", "form")["same"])

    def test_percent_encoding_survives_both_readers(self):
        self.assertTrue(all(p.run(t, "percent", "none", r)["same"] for t in p.TEXTS for r in ("form", "percent")))

    def test_gateways(self):
        self.assertFalse(p.run("title", "form", "percent_to_form", "form")["same"])
        r = p.run("title", "form", "form_to_percent", "form")
        self.assertEqual((r["same"], r["signature_raw"]), (True, False))
        self.assertFalse(p.run("offset", "percent", "decodes", "form")["same"])

    def test_same_rules_as_the_standard_library(self):
        self.assertEqual(parse_qs(urlencode({"q": "C++ basics"}))["q"], ["C++ basics"])
        self.assertEqual((parse_qs("q=a+b")["q"], unquote("a+b")), (["a b"], "a+b"))

    def test_counts_and_vectors(self):
        rows = [p.run(**x) for x in p.settings()]
        self.assertEqual((len(rows), sum(not r["same"] for r in rows)), (150, 46))
        vec = json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8"))
        self.assertEqual([[r["sent"], r["received"], r["read"], r["same"], r["signature_raw"], r["signature_rebuilt"]] for r in rows], [w for _, w in vec])

    def test_invalid_settings(self):
        for bad in ({"text": "x"}, {"writer": "x"}, {"gateway": "x"}, {"reader": "x"}):
            self.assertRaises(ValueError, p.run, **bad)


if __name__ == "__main__":
    unittest.main()
