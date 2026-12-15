"""What openai-python 3.69 reports about retries, measured against a local stub. Author: Sandeep Belgavi.

A small HTTP server on 127.0.0.1 answers GET /v1/models from a scripted list of statuses and headers.
The client points at it with `base_url`, so no provider is contacted and no real key is used: the key is
a random value made at run time, which the stub ignores. Each scenario records the `on_retry` events, the
`on_call_finished` event and the raw response's `call_summary`.
"""
from __future__ import annotations

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import openai

SCENARIOS = {
    "throttled_then_ok": [(429, {"retry-after-ms": "300"}), (503, {}), (200, {})],
    "long_retry_after": [(429, {"retry-after": "600"}), (200, {})],
    "server_says_no_retry": [(503, {"x-should-retry": "false"}), (200, {})],
    "always_503": [(503, {}), (503, {}), (503, {}), (503, {})],
}
_state = {"script": [], "hits": 0}


class _Stub(BaseHTTPRequestHandler):
    def do_GET(self):
        status, headers = _state["script"][min(_state["hits"], len(_state["script"]) - 1)]
        _state["hits"] += 1
        body = json.dumps({"object": "list", "data": []} if status == 200 else {"error": {"message": "stub", "type": "stub"}}).encode()
        self.send_response(status)
        for k, v in {**headers, "content-type": "application/json", "x-request-id": f"req-{_state['hits']}"}.items():
            self.send_header(k, v)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def run_scenario(base_url: str, script: list) -> dict:
    _state.update(script=script, hits=0)
    retries, finished = [], []
    client = openai.OpenAI(api_key=secrets.token_hex(8), base_url=base_url, max_retries=2,
                           on_retry=retries.append, on_call_finished=finished.append)
    row = {}
    try:
        raw = client.models.with_raw_response.list()
        s = raw.call_summary
        row["result"] = f"HTTP {raw.http_response.status_code}"
        row["call_summary"] = {"attempts_sent": s.attempts_sent, "retries_sent": s.retries_sent, "total_wait": round(s.total_wait, 3)}
    except openai.APIStatusError as e:
        row["result"] = f"raised {type(e).__name__} {e.status_code}"
        row["exception_has_call_summary"] = hasattr(e, "call_summary")
    row["stub_hits"] = _state["hits"]
    row["on_retry"] = [{"attempt": r.attempt, "next_attempt": r.next_attempt, "max_attempts": r.max_attempts,
                        "status": r.status_code, "reason": r.reason, "server_delay": r.server_delay,
                        "planned_delay": round(r.planned_delay, 3), "delay_source": r.delay_source} for r in retries]
    row["on_call_finished"] = [{"outcome": f.outcome, "stop_reason": f.stop_reason, "status": f.status_code,
                                "attempts_sent": f.attempts_sent, "retries_sent": f.retries_sent,
                                "total_wait": round(f.total_wait, 3), "request_id": f.request_id} for f in finished]
    return row


def run_all() -> dict:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{server.server_port}/v1"
        return {"openai": openai.__version__, "scenarios": {k: run_scenario(base, v) for k, v in SCENARIOS.items()}}
    finally:
        server.shutdown()


if __name__ == "__main__":
    print(json.dumps(run_all(), indent=1))
