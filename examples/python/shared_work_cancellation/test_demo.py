"""Shared work survives caller cancellation and is still bounded. Author: Sandeep Belgavi."""
import unittest
from demo import RESULT


class SharedWorkTests(unittest.TestCase):
    def test_cancelled_caller_does_not_cancel_fetch(self):
        self.assertEqual(RESULT["first_caller"], "cancelled")
        self.assertEqual(RESULT["second_caller"], "fetched catalogue")
        self.assertEqual(RESULT["fetches_started"], 1)

    def test_timeout_bounds_and_cleans_up(self):
        self.assertEqual(RESULT["hang"], "timed out")
        self.assertEqual(RESULT["locks_left"], [])


if __name__ == "__main__":
    unittest.main()
