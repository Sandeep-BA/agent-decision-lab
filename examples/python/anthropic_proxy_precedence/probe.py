"""Measure which hop an anthropic SDK client uses: direct, proxy A (env) or proxy B (proxy=).
Author: Sandeep Belgavi. Runs fully offline against local listeners; no provider call is made.
Usage: <venv python> proxy_probe.py  -> prints one JSON line per scenario.
"""
import json, os, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BODY = json.dumps({"id": "msg_local", "type": "message", "role": "assistant", "model": "fixture",
                   "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn",
                   "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}).encode()
HITS = []

def make(name):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            n = int(self.headers.get("content-length") or 0); self.rfile.read(n)
            HITS.append((name, self.path))
            self.send_response(200); self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(BODY))); self.end_headers(); self.wfile.write(BODY)
        def log_message(self, *a):
            pass
    return H

def serve(name):
    s = ThreadingHTTPServer(("127.0.0.1", 0), make(name)); threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]

SCENARIOS = [
    ("no proxy settings", {}, {}),
    ("HTTP_PROXY only", {"HTTP_PROXY": "A"}, {}),
    ("proxy= and HTTP_PROXY", {"HTTP_PROXY": "A"}, {"proxy": "B"}),
    ("proxy= and ALL_PROXY", {"ALL_PROXY": "A"}, {"proxy": "B"}),
    ("proxy= and NO_PROXY=localhost", {"NO_PROXY": "localhost"}, {"proxy": "B"}),
    ("proxy=, HTTP_PROXY, NO_PROXY=localhost", {"HTTP_PROXY": "A", "NO_PROXY": "localhost"}, {"proxy": "B"}),
    ("trust_env=False and HTTP_PROXY", {"HTTP_PROXY": "A"}, {"trust_env": False}),
    ("proxy= plus mounts bypass for localhost", {}, {"proxy": "B", "mounts_bypass": True}),
    ("HTTP_PROXY with NO_PROXY=localhost", {"HTTP_PROXY": "A", "NO_PROXY": "localhost"}, {}),
]

def child(env_spec, kw_spec, ports):
    import anthropic
    from anthropic import DefaultHttpxClient
    kw = {}
    if "proxy" in kw_spec: kw["proxy"] = f"http://127.0.0.1:{ports[kw_spec['proxy']]}"
    if "trust_env" in kw_spec: kw["trust_env"] = kw_spec["trust_env"]
    if kw_spec.get("mounts_bypass"): kw["mounts"] = {"all://localhost": None}
    client = anthropic.Anthropic(api_key="sk-test-local", base_url=f"http://localhost:{ports['UP']}",
                                 http_client=DefaultHttpxClient(**kw), max_retries=0)
    client.messages.create(model="fixture", max_tokens=8, messages=[{"role": "user", "content": "hi"}])

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        child(json.loads(sys.argv[2]), json.loads(sys.argv[3]), json.loads(sys.argv[4])); sys.exit(0)
    import anthropic
    ports = {"UP": serve("direct"), "A": serve("proxy A (env)"), "B": serve("proxy B (proxy=)")}
    for label, env_spec, kw_spec in SCENARIOS:
        env = {k: v for k, v in os.environ.items() if k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY")}
        for k, v in env_spec.items():
            env[k] = f"http://127.0.0.1:{ports[v]}" if v in ports else v
        HITS.clear()
        r = subprocess.run([sys.executable, __file__, "--child", json.dumps(env_spec), json.dumps(kw_spec), json.dumps(ports)],
                           env=env, capture_output=True, text=True, timeout=60)
        route = HITS[0][0] if HITS else ("error: " + r.stderr.strip().splitlines()[-1][:120] if r.stderr.strip() else "no request")
        print(json.dumps({"sdk": anthropic.__version__, "scenario": label, "route": route}))
