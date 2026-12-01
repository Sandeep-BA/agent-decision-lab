"""Author: Sandeep Belgavi. What a stop sequence does to an answer that contains it, and how to detect the cut.

Offline by default: summarises recorded/ollama-0.40.18.json. Live: `python example.py --live`
calls a local Ollama server (OLLAMA_HOST, default http://127.0.0.1:11434), native and
OpenAI-compatible endpoints, temperature 0, seed 7. No hosted provider is used.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
FENCE = "`" * 3
SENTINEL = "<<END-OF-ARTICLE>>"
PROMPT = ("Explain in two short paragraphs how to check an order status at a book store, "
          "then show a three-line Python example in a fenced code block.")
CASES = {"no_stop": {}, "stop_fence": {"stop": [FENCE]}, "stop_blank_line": {"stop": ["\n\n"]}, "num_predict_20": {"num_predict": 20}}


def finish(text, finish_reason):
    """Accept an answer only if it was not cut: not by the token limit, and ending with the agreed end marker."""
    if finish_reason == "length":
        raise ValueError("cut by the token limit")
    body = text.rstrip()
    if not body.endswith(SENTINEL):
        raise ValueError("no end marker: the answer was cut or the model ignored the instruction")
    return body[: -len(SENTINEL)].rstrip()


def fences_balanced(text):
    return text.count(FENCE) % 2 == 0 and text.count(FENCE) >= 2


def _post(host, path, body):
    req = urllib.request.Request(host + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def live(models=("qwen2.5:0.5b-instruct", "qwen2.5:1.5b")):
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    out = {"runs": {}}
    for m in models:
        runs = {}
        for name, opts in CASES.items():
            o = {"temperature": 0, "seed": 7, **opts}
            r = _post(host, "/api/chat", {"model": m, "stream": False, "options": o, "messages": [{"role": "user", "content": PROMPT}]})
            c = r["message"]["content"]
            runs[name] = {"done_reason": r.get("done_reason"), "eval_count": r.get("eval_count"), "chars": len(c), "has_code_fence": FENCE in c}
        for name, extra in {"compat_no_stop": {}, "compat_stop_fence": {"stop": [FENCE]}, "compat_max_tokens_20": {"max_tokens": 20}}.items():
            r = _post(host, "/v1/chat/completions", {"model": m, "temperature": 0, "seed": 7, "messages": [{"role": "user", "content": PROMPT}], **extra})
            ch = r["choices"][0]
            runs[name] = {"finish_reason": ch.get("finish_reason"), "chars": len(ch["message"]["content"])}
        out["runs"][m] = runs
    (HERE / "recorded" / "live.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def main():
    data = live() if "--live" in sys.argv else json.loads((HERE / "recorded" / "ollama-0.40.18.json").read_text(encoding="utf-8"))
    for m, runs in data["runs"].items():
        for name, r in runs.items():
            print(m, name, json.dumps({k: v for k, v in r.items() if k != "ends_with"}))


if __name__ == "__main__":
    main()
