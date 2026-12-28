"""Record how local models react to a retry after an invalid answer. Author: Sandeep Belgavi.

python record.py MODEL [MODEL ...]     talks to Ollama on 127.0.0.1:11434 and writes recorded.json
"""
import json
import sys
import urllib.request

from tasks import SCHEMA, SYSTEM, TASKS, problems

HOST = "http://127.0.0.1:11434"
RETRIES = 3
SHORT = "Your last answer was rejected: {}. Send the corrected JSON object only."


def post(path, body):
    req = urllib.request.Request(HOST + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def ask(model, messages, temperature, seed, schema=None):
    r = post("/api/chat", {**({"format": schema} if schema else {}), "model": model, "messages": messages, "stream": False, "options": {"temperature": temperature, "seed": seed, "num_predict": 160}})
    return r["message"]["content"]


def retry(model, first, strategy, base, task):
    """Up to RETRIES further attempts. Returns the answers in order and stops at the first valid one."""
    answers, last = [], first
    for n in range(1, RETRIES + 1):
        messages, temperature, seed = base, 0, 1
        if strategy == "new seed":
            seed = 1 + n
        elif strategy == "temperature 0.7":
            temperature, seed = 0.7, 1 + n
        elif strategy == "send the error":
            messages = base + [{"role": "assistant", "content": last}, {"role": "user", "content": SHORT.format("; ".join(problems(last, task)))}]
        last = ask(model, messages, temperature, seed)
        answers.append(last)
        if not problems(last, task):
            break
    return answers


if __name__ == "__main__":
    out = {"ollama": json.load(urllib.request.urlopen(HOST + "/api/version"))["version"], "retries": RETRIES, "runs": []}
    for model in sys.argv[1:]:
        for i, task in enumerate(TASKS):
            base = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["text"]}]
            first = ask(model, base, 0, 1)
            row = {"model": model, "task": i, "first": first, "problems": problems(first, task)}
            if row["problems"]:
                row["retries"] = {s: retry(model, first, s, base, task) for s in ("same request", "new seed", "temperature 0.7", "send the error")}
                row["schema"] = ask(model, base, 0, 1, SCHEMA)
            out["runs"].append(row)
            print(model, i, row["problems"], flush=True)
    with open("recorded.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
