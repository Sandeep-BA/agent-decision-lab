"""Expected outcomes from the article. Author: Sandeep Belgavi."""
import unittest
from demo import replay


def released(log):
    return [(e["tick"], e["step"]) for e in log if e["decision"] == "deliver"]


class ResequencerTests(unittest.TestCase):
    def test_article_timeline(self):
        self.assertEqual(released(replay("late3")), [(1, 1), (2, 2), (6, 3), (6, 4), (6, 5), (6, 6), (7, 7), (8, 8)])

    def test_timeout_boundary(self):
        log = replay("late3", gap_timeout=2)
        self.assertIn({"tick": 5, "decision": "lost", "step": 3}, log)
        self.assertIn({"tick": 6, "decision": "late", "step": 3}, log)
        self.assertNotIn("lost", [e["decision"] for e in replay("late3", gap_timeout=3)])

    def test_capacity_boundary(self):
        self.assertIn({"tick": 5, "decision": "lost", "step": 3}, replay("late3", capacity=2))
        self.assertNotIn("lost", [e["decision"] for e in replay("late3", capacity=3)])

    def test_deliver_policy_is_out_of_order(self):
        log = replay("late3", gap_timeout=2, late_policy="deliver")
        order = [e["step"] for e in log if e["decision"] in ("deliver", "out_of_order")]
        self.assertEqual(order, [1, 2, 4, 5, 6, 3, 7, 8])

    def test_lost_step_released_at_tick_7(self):
        log = replay("lost3")
        self.assertIn({"tick": 7, "decision": "lost", "step": 3}, log)
        self.assertEqual(released(log)[2:], [(7, 4), (7, 5), (7, 6), (7, 7), (7, 8)])

    def test_duplicates_dropped(self):
        log = replay("duplicate")
        self.assertEqual([e["step"] for e in log if e["decision"] == "deliver"], [1, 2, 3, 4, 5, 6])
        self.assertEqual(sum(e["decision"] == "duplicate" for e in log), 1)


if __name__ == "__main__":
    unittest.main()
