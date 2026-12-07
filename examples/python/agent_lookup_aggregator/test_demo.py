"""Expected outcomes for the lookup aggregator. Author: Sandeep Belgavi."""
import itertools, unittest
from dataclasses import replace
from aggregator import Config, simulate
from demo import RESULTS


class AggregatorTests(unittest.TestCase):
    def test_default_sends_three_versions(self):
        r = RESULTS["default"]
        self.assertEqual((r["completed_at_ms"], r["first_decision"], r["final_decision"], r["versions_sent"], r["late_arrivals"]),
                         (1000, "reply_pending", "answer_customer", 3, 2))
        self.assertEqual(r["missing_at_first"], ["fraud", "returns"])

    def test_discard_late_leaves_pending_reply(self):
        r = RESULTS["discard_late"]
        self.assertEqual((r["versions_sent"], r["final_decision"], r["discarded_late"]), (1, "reply_pending", 2))

    def test_primary_rule_tells_wrong_status(self):
        r = RESULTS["primary_2000"]
        self.assertEqual((r["completed_at_ms"], r["final_delivery"], r["wrong_status_replies"]), (1500, "in_transit", 2))

    def test_quorum_asks_a_person(self):
        self.assertEqual(RESULTS["quorum_2000"]["final_decision"], "ask_a_person")

    def test_fraud_hold(self):
        self.assertEqual((RESULTS["fraud_hold_all_3000"]["completed_at_ms"], RESULTS["fraud_hold_all_3000"]["outcome"]), (1500, "held_for_review"))
        self.assertEqual(RESULTS["fraud_hold_no_early_stop"]["completed_at_ms"], 2600)

    def test_all_rule_one_complete_reply(self):
        r = RESULTS["all_3000"]
        self.assertEqual((r["completed_at_ms"], r["versions_sent"], r["outcome"]), (2600, 1, "complete_answer"))

    def test_agreeing_trackers_make_conflict_rule_irrelevant(self):
        finals = {simulate(replace(Config(), tracker_b_agrees=True, conflict=c))["final_delivery"] for c in ("primary", "latest", "quorum")}
        self.assertEqual(finals, {"delivered"})

    def test_invariants(self):
        for rule, dl, rt, fraud, stop, conflict, late in itertools.product(["all", "required"], range(100, 5001, 700), [100, 1600, 2600, 6000], ["clear", "hold"], [True, False], ["primary", "latest", "quorum"], ["amend", "discard"]):
            r = simulate(Config(rule, dl, rt, fraud, stop, conflict, late))
            self.assertGreaterEqual(r["versions_sent"], 1)
            self.assertLessEqual(r["completed_at_ms"], dl)
            self.assertLessEqual(r["discarded_late"], r["late_arrivals"])
            if late == "discard":
                self.assertEqual(r["versions_sent"], 1)

    def test_rejects_unknown_option(self):
        with self.assertRaises(ValueError):
            simulate(replace(Config(), conflict="vote"))


if __name__ == "__main__":
    unittest.main()
