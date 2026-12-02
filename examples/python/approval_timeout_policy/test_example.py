"""Author: Sandeep Belgavi. Expected outcomes of the approval-deadline example (same table as the article)."""
import json
import unittest
from pathlib import Path

import example

HERE = Path(__file__).parent
FIX = example.load_fixtures()


def desk_with(rid="CASE-1", rc="medium"):
    d = example.Desk()
    d.raise_request(rid, rc)
    return d


class Morning(unittest.TestCase):
    def test_expected_file_matches(self):
        expected = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
        actual = json.loads(json.dumps({n: example.replay(s) for n, s in FIX.items()}))
        self.assertEqual(actual, expected)

    def test_article_table(self):
        out = example.replay(FIX["morning"])["outcomes"]
        want = {"CASE-5101": ("approved", "09:20"), "CASE-5102": ("applied", "10:00"), "CASE-5103": ("denied", "10:30"),
                "CASE-5104": ("approved", "11:30"), "CASE-5105": ("denied", "12:00"), "CASE-5106": ("expired", "13:00"),
                "CASE-5107": ("approved", "12:59"), "CASE-5108": ("approved", "11:01")}
        self.assertEqual({k: (v["state"], v["at"]) for k, v in out.items()}, want)
        self.assertEqual(out["CASE-5104"]["decided_by"], "reviewer_b")

    def test_counts_and_outbox(self):
        r = example.replay(FIX["morning"])
        self.assertEqual(r["counts"], {"applied": 1, "approved": 4, "denied": 2, "expired": 1})
        # Exactly one outbox intent per action that will run; none for denied or expired requests.
        self.assertEqual(sorted(r["outbox"]), ["CASE-5101", "CASE-5102", "CASE-5104", "CASE-5107", "CASE-5108"])
        self.assertEqual(r["outbox"]["CASE-5102"], "execute_then_review")


class Transitions(unittest.TestCase):
    def test_answer_at_the_deadline_loses_to_the_timer(self):
        d = desk_with(rc="high")
        self.assertFalse(d.answer("CASE-1", "reviewer_a", "approve", 240, 1))
        self.assertEqual(d.sweep(240), [("CASE-1", "expired")])

    def test_answer_one_minute_before_wins_and_timer_is_a_no_op(self):
        d = desk_with(rc="high")
        self.assertTrue(d.answer("CASE-1", "reviewer_a", "approve", 239, 1))
        self.assertEqual(d.sweep(240), [])
        self.assertEqual(d.row("CASE-1")["state"], "approved")

    def test_late_answer_is_audited_not_applied(self):
        d = desk_with(rc="high")
        d.sweep(240)
        self.assertFalse(d.answer("CASE-1", "reviewer_a", "approve", 250, 2))
        audit = d.db.execute("SELECT result FROM audit WHERE event LIKE 'approve%'").fetchone()[0]
        self.assertEqual(audit, "ignored (expired)")
        self.assertEqual(d.outbox(), {})

    def test_answer_for_an_older_version_is_rejected(self):
        d = desk_with()
        d.sweep(120)  # escalation bumps the version from 1 to 2
        self.assertFalse(d.answer("CASE-1", "reviewer_b", "approve", 130, 1))
        self.assertTrue(d.answer("CASE-1", "reviewer_b", "approve", 130, 2))

    def test_second_approver_only_after_escalation(self):
        d = desk_with()
        self.assertFalse(d.answer("CASE-1", "reviewer_b", "approve", 30, 1))
        self.assertFalse(d.answer("CASE-1", "someone_else", "approve", 30, 1))
        self.assertEqual(d.row("CASE-1")["state"], "pending")

    def test_timer_firing_twice_is_harmless(self):
        d = desk_with(rc="low")
        self.assertEqual(d.sweep(60), [("CASE-1", "applied")])
        self.assertEqual(d.sweep(60), [])
        self.assertEqual(d.outbox(), {"CASE-1": "execute_then_review"})

    def test_delayed_sweep_grants_no_fresh_time(self):
        d = desk_with()
        self.assertEqual(d.sweep(200), [("CASE-1", "escalated"), ("CASE-1", "denied")])
        self.assertEqual(d.row("CASE-1")["deadline"], 180)

    def test_delayed_sweeper_scenario(self):
        r = example.replay(FIX["delayed_sweeper"])
        self.assertEqual(r["counts"], {"applied": 1, "approved": 2, "denied": 4, "expired": 1})
        self.assertFalse(any(e.get("won") for e in r["events"] if e.get("id") in ("CASE-5104", "CASE-5106", "CASE-5108")))


if __name__ == "__main__":
    unittest.main()
