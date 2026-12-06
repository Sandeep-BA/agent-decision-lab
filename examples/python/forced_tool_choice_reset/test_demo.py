"""Forced tool choice must be sent once. Author: Sandeep Belgavi."""
import unittest
from demo import RESULT
from loop import choose_tool_setting


class ForcedChoiceTests(unittest.TestCase):
    def test_reset_finishes(self):
        self.assertEqual(RESULT["reset"]["model_calls"], 2)
        self.assertEqual(RESULT["reset"]["settings_sent"], ["lookup_return", "auto"])

    def test_no_reset_loops(self):
        self.assertEqual(RESULT["no_reset"]["result"], "turn limit reached")
        self.assertEqual(set(RESULT["no_reset"]["settings_sent"]), {"lookup_return"})

    def test_forced_setting_never_sent_twice_with_reset(self):
        self.assertEqual(choose_tool_setting(1, ["lookup_return"]), "auto")
        self.assertEqual(RESULT["reset"]["settings_sent"].count("lookup_return"), 1)


if __name__ == "__main__":
    unittest.main()
