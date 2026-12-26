"""Check the two recorded runs. Author: Sandeep Belgavi."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class MeasuredTest(unittest.TestCase):
    def setUp(self):
        self.old, self.new = (json.loads((HERE / f"measured_{v}.json").read_text(encoding="utf-8")) for v in ("1.26.1", "1.26.2"))
        self.assertEqual((self.old["version"], self.new["version"]), ("1.26.1", "1.26.2"))

    def test_memory_of_the_first_session(self):
        key = "tasks_shown_to_the_model_in_the_second_session"
        self.assertEqual(self.old[key], ["Refund CASE-2801 for Jenya", "Which case did we discuss?"])
        self.assertEqual(self.new[key], ["Which case did we discuss?"])

    def test_variables(self):
        key = "second_session_reads_the_variable"
        self.assertEqual((self.old[key], self.new[key]), (True, False))
        self.assertTrue(self.new["first_session_reads_the_variable"])

    def test_uploads_with_the_same_name(self):
        self.assertEqual(self.old["uploads"], [["invoice.txt", "B"]])
        self.assertEqual(self.new["uploads"], [["<session>/invoice.txt", "A"], ["<session>/invoice.txt", "B"]])

    def test_defaults_and_breaking_changes(self):
        self.assertEqual((self.old["share_default"], self.new["share_default"]), (True, False))
        self.assertEqual((self.old["custom_executor"], self.new["custom_executor"]), ("accepted", "ValueError"))
        self.assertEqual((self.old["factory"], self.new["factory"]), ("AttributeError", "accepted"))
        key = "state_set_before_the_ui_is_visible"
        self.assertEqual((self.old[key], self.new[key]), (True, False))


if __name__ == "__main__":
    unittest.main()
