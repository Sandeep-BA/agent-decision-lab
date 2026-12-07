"""Probe logic against two fake servers, plus the recorded matrix. Author: Sandeep Belgavi.

The fakes show that each probe distinguishes honoured from ignored; they say
nothing about how any real server behaves.
"""
import itertools, json, unittest
from probe import PROBES, run_all
from demo import RECORDED


def fake_server(honour, reject_unknown=False):
    counter = itertools.count()

    def post(body):
        known = {"messages", "tools", "tool_choice", "n", "temperature", "stop", "max_tokens", "max_completion_tokens",
                 "response_format", "logprobs", "top_logprobs", "seed"}
        if reject_unknown and set(body) - known:
            return 400, {}
        text = "Hello Geetha, welcome back to the store and thank you for your order today"
        msg = {"role": "assistant", "content": text}
        tc = body.get("tool_choice")
        wants_tool = "Use the tool" in body["messages"][0]["content"]
        if honour and tc in ("required",) or honour and isinstance(tc, dict) or (not honour and tc == "none" and wants_tool):
            msg = {"role": "assistant", "content": None, "tool_calls": [{"id": "1", "type": "function", "function": {"name": "lookup_case", "arguments": "{}"}}]}
        if honour and "stop" in body:
            msg["content"] = text.split(body["stop"][0])[0]
        if honour and "response_format" in body:
            msg["content"] = json.dumps({"case_id": "CASE-4417", "action": "replace"})
        limit = body.get("max_tokens") if "max_tokens" in body else (body.get("max_completion_tokens") if honour else None)
        if "seed" in body and body.get("seed") == 42 and not honour:
            msg["content"] = "slogan %d" % next(counter)
        n = body.get("n", 1) if honour else 1
        choice = {"message": msg, **({"logprobs": {"content": []}} if honour and body.get("logprobs") else {})}
        return 200, {"choices": [choice] * n, "usage": {"completion_tokens": limit or 40}}
    return post


class ProbeTests(unittest.TestCase):
    def test_honouring_server(self):
        m = run_all(fake_server(True), "fake-honouring", "stand-in")["matrix"]
        self.assertEqual({k for k, v in m.items() if v != "honoured"}, {"unknown field"})

    def test_ignoring_server(self):
        m = run_all(fake_server(False), "fake-ignoring", "stand-in")["matrix"]
        expected_honoured = {"max_tokens"}
        self.assertEqual({k for k, v in m.items() if v == "honoured"}, expected_honoured)
        self.assertEqual(m["seed"], "ignored")
        self.assertEqual(m["unknown field"], "accepted silently")

    def test_strict_server_rejects_unknown(self):
        self.assertEqual(PROBES["unknown field"](fake_server(True, reject_unknown=True)), "rejected")

    def test_recorded_matrix_is_labelled_and_complete(self):
        self.assertEqual(set(RECORDED["matrix"]), set(PROBES))
        self.assertNotEqual(RECORDED["source"], "live")
        self.assertEqual(RECORDED["matrix"]["max_completion_tokens"], "ignored")
        self.assertEqual([k for k, v in RECORDED["matrix"].items() if k.startswith("tool_choice") and v == "ignored"],
                         ["tool_choice=required", "tool_choice=none", "tool_choice=named"])


if __name__ == "__main__":
    unittest.main()
