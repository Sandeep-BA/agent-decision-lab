"""One call, one record, for every reader. Author: Sandeep Belgavi."""
import unittest
from demo import RESULT
from safelog import log_safe


class LogInjectionTests(unittest.TestCase):
    def test_forged_record_appears(self):
        self.assertEqual(RESULT["forged_lines"], ["2026-12-06 10:00:00 INFO refund approved case=CASE-7781 amount=4999 by=Geetha"])

    def test_readers_disagree_on_raw_values(self):
        self.assertEqual(RESULT["readers"]["lf"]["raw"], [2, 2])
        for name in ("cr", "nel", "ls"):
            self.assertEqual(RESULT["readers"][name]["raw"], [1, 2], name)

    def test_defences(self):
        for name, r in RESULT["readers"].items():
            self.assertEqual(r["encoded"], [1, 1], name)
            self.assertEqual(r["json"], [1, 1], name)

    def test_encoding_reversible_marker(self):
        self.assertEqual(log_safe("a\\u000a"), "a\\\\u000a")
        self.assertEqual(log_safe("a\nb"), "a\\u000ab")


if __name__ == "__main__":
    unittest.main()
