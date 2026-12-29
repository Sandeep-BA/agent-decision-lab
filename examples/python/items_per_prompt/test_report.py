"""Checks of the parsers and the recorded run; no model is called. Author: Sandeep Belgavi."""
import unittest

import report as r
import tasks as t

RUN = {m: r.summary(rec) for m, rec in r.load().items()}


class ItemsPerPromptTest(unittest.TestCase):
    def test_parsers(self):
        self.assertEqual((t.parse_single("Wrong item."), t.parse_single("late or damaged"), t.parse_single("unknown")), ("wrong_item", None, None))
        self.assertEqual(t.parse_batch("1: late\n3: praise\n3: late", 3), ["late", None, None])

    def test_orders_contain_every_message_once(self):
        self.assertEqual([sorted(o) for o in t.orders()], [list(range(16))] * 5)

    def test_middle_model_depends_on_the_order(self):
        m = RUN["qwen2.5:1.5b"]
        self.assertEqual((m["one per prompt, right of 16"], m["eight per prompt"]["right of 16, per order"]), (16, [13, 16, 16, 12, 16]))
        self.assertEqual(m["eight per prompt"]["messages whose label depends on the order"], 6)
        self.assertEqual(m["unclear message after seven equal ones"]["no answer"], 14)

    def test_largest_model_is_stable_without_schema(self):
        m = RUN["llama3.2:latest"]
        self.assertEqual((m["eight per prompt"]["right of 16, per order"], m["eight per prompt with schema"]["right of 16, per order"]), ([16] * 5, [16, 16, 15, 15, 15]))
        self.assertEqual(m["unclear message after seven equal ones"]["label of the neighbours"], 0)

    def test_schema_repairs_the_form_and_not_the_labels(self):
        m = RUN["qwen2.5:0.5b-instruct"]
        self.assertEqual((m["eight per prompt"]["no answer, per order"], m["eight per prompt with schema"]["no answer, per order"]), ([16] * 5, [0] * 5))
        self.assertLess(max(m["eight per prompt with schema"]["right of 16, per order"]), 8)


if __name__ == "__main__":
    unittest.main()
