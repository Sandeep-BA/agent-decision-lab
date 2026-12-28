"""Tests for the retry companion. They read the recorded run and call no model. Author: Sandeep Belgavi."""
import json
import unittest

from report import first_answers, load, single_steps, table
from tasks import TASKS, clean, correct, problems


class RetryTest(unittest.TestCase):
    def setUp(self):
        self.data = load()

    def test_validator(self):
        good = json.dumps(TASKS[0]["want"])
        self.assertEqual((problems(good, TASKS[0]), correct(good, TASKS[0])), ([], True))
        self.assertTrue(problems("```json\n" + good + "\n```", TASKS[0]))
        self.assertTrue(problems("[]", TASKS[0]))
        self.assertTrue(problems(json.dumps({**TASKS[0]["want"], "books": True}), TASKS[0]))

    def test_first_answers(self):
        self.assertEqual(list(first_answers(self.data).values()), [[12, 1, 1], [12, 1, 1], [12, 9, 6]])

    def test_a_repeat_mostly_returns_the_same_text(self):
        t = table(self.data)["all"]
        got = {s: tuple(r.values()) for s, r in t.items()}
        self.assertEqual(got, {"same request": (25, 73, 66, 1, 1), "new seed": (25, 73, 66, 1, 1),
                               "temperature 0.7": (25, 71, 32, 9, 3), "send the error": (25, 65, 45, 5, 1)})

    def test_a_new_seed_changes_nothing_at_temperature_zero(self):
        for run in self.data["runs"]:
            if run["problems"]:
                self.assertEqual(run["retries"]["same request"], run["retries"]["new seed"])

    def test_the_example_in_the_error_text_was_copied(self):
        small = [r["retries"]["send the error"][-1] for r in self.data["runs"] if r["problems"] and r["model"].startswith("qwen2.5:0.5b")]
        valid = [json.loads(a)["case"] for a in small if not problems(a, TASKS[0])]
        self.assertEqual(valid, ["CASE-1234"] * 3)

    def test_cleaning_and_schema(self):
        self.assertEqual(single_steps(self.data), {"clean in code": [25, 12, 6], "schema, one call": [25, 12, 7]})
        self.assertEqual(clean("no json"), "no json")
        self.assertEqual(json.loads(clean('```json\n{"case": "case-1"}\n```')), {"case": "CASE-1"})


if __name__ == "__main__":
    unittest.main()
