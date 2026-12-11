"""Tests for the case-routing chain. Author: Sandeep Belgavi."""
import json, pathlib, unittest
import chain as m

class ChainTests(unittest.TestCase):
    def test_matches_expected_output(self):
        expected = json.loads(pathlib.Path(__file__).with_name("expected_output.json").read_text())
        self.assertEqual(json.loads(json.dumps(m.report())), expected)
    def test_agent_first_answers_a_duplicate(self):
        r, _ = m.run_chain(m.configuration("agent_first"), m.CASES[-1])
        self.assertEqual((r.handler, r.decision), ("agent", "ask_for_receipt"))
    def test_agent_late_leaves_duplicates_to_rules(self):
        r, _ = m.run_chain(m.configuration("agent_late_live"), m.CASES[-1])
        self.assertEqual((r.handler, r.decision), ("duplicate", "merge"))
    def test_out_of_contract_proposal_passes_to_people(self):
        r, trace = m.run_chain(m.configuration("agent_late_live"), m.CASES[7])
        self.assertEqual(r.handler, "human_queue")
        self.assertIn("outside the agent contract", trace[-2].reason)
    def test_shadow_never_handles(self):
        out = m.report()["agent_late_shadow"]
        self.assertFalse(any(r["handler"] == "agent" for r in out["rows"]))
        self.assertEqual(len(out["shadow_log"]), 3)
    def test_budget_spent_passes(self):
        chain = [m.AgentHandler(budget=0), m.HumanQueue()]
        r, trace = m.run_chain(chain, m.CASES[2])
        self.assertEqual(r.handler, "human_queue"); self.assertEqual(trace[0].reason, "agent budget spent")
    def test_missing_terminal_handler_raises(self):
        with self.assertRaises(RuntimeError):
            m.run_chain([m.DuplicateHandler()], m.CASES[0])

if __name__ == "__main__":
    unittest.main()
