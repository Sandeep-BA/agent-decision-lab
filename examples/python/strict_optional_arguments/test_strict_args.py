"""Tests for strict conversion of MCP tool schemas. Author: Sandeep Belgavi."""
import asyncio
import importlib.metadata
import unittest

from server_styles import still_mandatory, styles
from strict_args import NOTES, probe

VERSION = tuple(int(x) for x in importlib.metadata.version("openai-agents").split(".")[:2])


class StrictTests(unittest.TestCase):
    def test_without_conversion_nothing_is_added(self):
        r = asyncio.run(probe(False))
        self.assertEqual(r["received"], {"case_id": "CASE-9402"})
        self.assertEqual(r["answer"], "ok")

    def test_conversion_requires_every_property(self):
        self.assertEqual(sorted(asyncio.run(probe(True))["required"]), sorted(NOTES["properties"]))

    @unittest.skipUnless(VERSION < (0, 29), "older behaviour")
    def test_old_version_sends_invented_values(self):
        r = asyncio.run(probe(True))
        self.assertEqual((r["received"]["first"], r["received"]["last"]), (1, 1))
        self.assertTrue(r["answer"].startswith("error"))

    @unittest.skipUnless(VERSION >= (0, 29), "newer behaviour")
    def test_new_version_omits_what_was_optional(self):
        r = asyncio.run(probe(True))
        self.assertNotIn("first", r["received"])
        self.assertNotIn("last", r["received"])
        self.assertEqual(r["answer"], "ok")

    @unittest.skipUnless(VERSION >= (0, 29), "newer behaviour")
    def test_two_things_that_still_need_care(self):
        r = asyncio.run(probe(True))
        self.assertIsNone(r["received"]["assignee"])          # a null that the server declared itself is kept
        self.assertEqual(r["received"]["sort"], "oldest")     # an enum without a type stays mandatory

    @unittest.skipUnless(VERSION >= (0, 29), "newer behaviour")
    def test_an_enum_class_stays_mandatory_and_the_scan_finds_it(self):
        r = styles()
        self.assertEqual({k: (v["strict"], v["can_be_left_out"]) for k, v in r.items()},
                         {"literal": (True, True), "enum_class": (True, False), "optional_enum": (False, True)})
        self.assertEqual({k: v["still_mandatory"] for k, v in r.items()}, {"literal": [], "enum_class": ["sort"], "optional_enum": []})
        self.assertEqual(still_mandatory(NOTES), ["sort"])


if __name__ == "__main__":
    unittest.main()
