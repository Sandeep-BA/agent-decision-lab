"""Tests for the step-outcome model and the recorded probes. Author: Sandeep Belgavi."""
import json, pathlib, unittest
from step_outcome import PRECEDENCE_1_3_1, step_outcome, supervisor
HERE = pathlib.Path(__file__).parent
load = lambda n: json.loads((HERE / n).read_text())

class Tests(unittest.TestCase):
    def test_interrupt_beats_drain(self):
        self.assertEqual(step_outcome(["drain", "interrupt"]), "interrupt")
    def test_error_beats_everything(self):
        self.assertEqual(step_outcome(["drain", "interrupt", "error"]), "error")
    def test_old_precedence_auto_resumes_past_breakpoint(self):
        self.assertEqual(supervisor(step_outcome(["interrupt", "drain"], PRECEDENCE_1_3_1)), "resume automatically with invoke(None)")
    def test_recorded_breakpoint_probe(self):
        self.assertTrue(load("probe_breakpoint_langgraph_1.3.1.json")["issue_refund_ran_without_approval"])
        new = load("probe_breakpoint_langgraph_1.3.2.json")
        self.assertFalse(new["issue_refund_ran_without_approval"])
        self.assertEqual(new["reindex_a_runs_after_approval"], 1)
    def test_recorded_rerun_probe(self):
        self.assertEqual(load("probe_rerun_langgraph_1.3.1.json")["runs"]["exit"]["tickets_opened"], 2)
        self.assertEqual(load("probe_rerun_langgraph_1.3.2.json")["runs"]["exit"]["tickets_opened"], 1)
        self.assertEqual(load("probe_rerun_langgraph_1.3.1.json")["runs"]["async"]["tickets_opened"], 1)

if __name__ == "__main__":
    unittest.main()
