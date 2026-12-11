"""Tests for the pending tool-call rule. Author: Sandeep Belgavi."""
import json, pathlib, unittest
from pending import CASE_4471, pending_tool_calls, route_to_tools

class PendingTests(unittest.TestCase):
    def test_rejected_call_is_not_pending(self):
        self.assertEqual([c["id"] for c in pending_tool_calls(CASE_4471)], ["c1"])
    def test_bare_edge_reruns_the_rejected_call(self):
        self.assertEqual([[c["name"] for c in t] for t in route_to_tools(CASE_4471, "bare_edge")], [["lookup_order", "issue_refund"]])
    def test_pending_route_one_task_per_call(self):
        self.assertEqual(route_to_tools(CASE_4471[:2], "pending"), [[CASE_4471[1]["tool_calls"][0]], [CASE_4471[1]["tool_calls"][1]]])
    def test_nothing_pending_means_no_tasks(self):
        msgs = CASE_4471 + [{"role": "tool", "tool_call_id": "c1", "content": "order BK-2207"}]
        self.assertEqual(route_to_tools(msgs, "pending"), [])
    def test_recorded_probe_outputs(self):
        here = pathlib.Path(__file__).parent
        old = json.loads((here / "probe_output_langchain_1.5.3.json").read_text())
        new = json.loads((here / "probe_output_langchain_1.6.0.json").read_text())
        pick = lambda o, order: next(r for r in o["runs"] if r["middleware_order"] == order)
        self.assertTrue(pick(old, "jumper_first")["rejected_refund_executed"])
        self.assertFalse(pick(new, "jumper_first")["rejected_refund_executed"])
        self.assertTrue(pick(new, "hitl_first")["rejected_refund_executed"])
        self.assertFalse(pick(new, "hitl_first")["interrupted"])

if __name__ == "__main__":
    unittest.main()
