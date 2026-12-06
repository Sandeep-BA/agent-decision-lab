"""Control bus behaviour. Author: Sandeep Belgavi."""
import unittest
from control import Store, Worker
from demo import RESULT


class ControlBusTests(unittest.TestCase):
    def test_partial_application_visible(self):
        self.assertEqual(RESULT["lagging_after_publish"], ["w-05"])

    def test_drain_waits_for_blocked_run(self):
        self.assertEqual(RESULT["undrained"], ["w-02"])
        self.assertFalse(RESULT["refund_intake_on_w01"])

    def test_tool_call_not_interrupted(self):
        s = Store(); w = Worker("w-x", s)
        w.runs["r"] = {"step": 0, "in_tool_call": True, "blocked": False, "models": []}
        s.publish(drafting_model="drafter-2026-12")
        self.assertFalse(w.at_step_boundary())
        self.assertEqual(w.applied.drafting_model, "drafter-2026-11")
        w.runs["r"]["in_tool_call"] = False
        self.assertTrue(w.at_step_boundary())
        w.step("r")
        self.assertEqual(w.runs["r"]["models"], ["drafter-2026-12"])

    def test_refuses_older_version(self):
        s = Store(); w = Worker("w-y", s); s.publish(drain=False); w.at_step_boundary()
        with self.assertRaises(ValueError):
            w.offer(1)


if __name__ == "__main__":
    unittest.main()
