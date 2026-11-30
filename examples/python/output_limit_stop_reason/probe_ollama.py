"""Author: Sandeep Belgavi. Ask a local Ollama model for JSON with a small and a large output budget,
through the native API and the OpenAI-compatible endpoint, and record the stop reason and whether the text parses.
Needs Ollama running locally with qwen2.5:0.5b-instruct pulled. Run: python probe_ollama.py > measured-ollama.json
"""
import json, os, urllib.request

BASE = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
PROMPT = "Return JSON with key lines: an array of 6 objects, each with isbn (13 digits), title and qty, for a bookstore order."


def post(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def parses(text):
    try:
        json.loads(text)
        return True
    except ValueError:
        return False


out = {"version": json.load(urllib.request.urlopen(BASE + "/api/version"))["version"], "runs": []}
for budget in (40, 600):
    native = post("/api/chat", {"model": "qwen2.5:0.5b-instruct", "stream": False, "format": "json",
                                "options": {"temperature": 0, "seed": 7, "num_predict": budget},
                                "messages": [{"role": "user", "content": PROMPT}]})
    text = native["message"]["content"]
    out["runs"].append({"api": "native /api/chat", "budget": budget, "stop": native.get("done_reason"),
                        "output_tokens": native.get("eval_count"), "parses": parses(text), "tail": text[-40:]})
    compat = post("/v1/chat/completions", {"model": "qwen2.5:0.5b-instruct", "temperature": 0, "seed": 7, "max_tokens": budget,
                                           "response_format": {"type": "json_object"},
                                           "messages": [{"role": "user", "content": PROMPT}]})
    choice = compat["choices"][0]
    text = choice["message"]["content"]
    out["runs"].append({"api": "OpenAI-compatible /v1/chat/completions", "budget": budget, "stop": choice.get("finish_reason"),
                        "output_tokens": compat.get("usage", {}).get("completion_tokens"), "parses": parses(text), "tail": text[-40:]})
print(json.dumps(out, indent=2))
