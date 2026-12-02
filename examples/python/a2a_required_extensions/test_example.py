"""Author: Sandeep Belgavi. Required-extension enforcement: the stdlib rule and the installed SDK."""
import asyncio
import importlib.util
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
EXT = example.EXT
CARD = [{"uri": EXT, "required": True}, {"uri": "https://example.com/ext/gift-note/v1", "required": False}]


class MissingRequired(unittest.TestCase):
    def test_nothing_declared(self):
        self.assertEqual(example.missing_required(CARD, []), [EXT])

    def test_exact_uri(self):
        self.assertEqual(example.missing_required(CARD, [EXT]), [])

    def test_trailing_slash_is_a_different_uri(self):
        self.assertEqual(example.missing_required(CARD, [EXT + "/"]), [EXT])

    def test_optional_extensions_are_never_missing(self):
        self.assertEqual(example.missing_required(CARD[1:], []), [])


@unittest.skipUnless(importlib.util.find_spec("a2a"), "pip install -r requirements-1.4.0.txt (or -1.3.1)")
class InstalledSdk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = asyncio.run(example.probe())
        cls.rows = {(r["option"], r["declared"]): r for r in cls.out["rows"]}

    def test_matches_recording_for_this_version(self):
        path = HERE / f"expected-{self.out['a2a-sdk']}.json"
        if not path.exists():
            self.skipTest(f"no recording for a2a-sdk {self.out['a2a-sdk']}")
        self.assertEqual(json.loads(json.dumps(self.out)), json.loads(path.read_text(encoding="utf-8")))

    def test_default_lets_every_request_reach_the_executor(self):
        for label in example.DECLARED:
            self.assertTrue(self.rows[("not set", label)]["executor_ran"], label)

    def test_opt_in_rejects_before_the_executor(self):
        if not self.out["has_option"]:
            self.assertEqual(self.rows[(True, "none")]["outcome"], "option not accepted by this version")
            return
        self.assertEqual(self.rows[(False, "none")]["outcome"], "executor ran")
        self.assertEqual((self.rows[(True, "none")]["outcome"], self.rows[(True, "none")]["executor_ran"]),
                         ("rejected: ExtensionSupportRequiredError", False))
        self.assertTrue(self.rows[(True, "exact URI")]["executor_ran"])
        self.assertFalse(self.rows[(True, "trailing slash")]["executor_ran"])

    def test_stdlib_rule_agrees_with_the_sdk(self):
        if not self.out["has_option"]:
            self.skipTest("option not available in this version")
        for label, requested in example.DECLARED.items():
            sdk_rejects = not self.rows[(True, label)]["executor_ran"]
            self.assertEqual(bool(example.missing_required([{"uri": EXT, "required": True}], requested)), sdk_rejects, label)


if __name__ == "__main__":
    unittest.main()
