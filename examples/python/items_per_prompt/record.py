"""Record answers of local models for one message per prompt and for eight. Author: Sandeep Belgavi.

Usage: python record.py MODEL [MODEL ...]   (needs a local Ollama server; writes recorded_MODEL.json)
"""
import json
import re
import sys
import urllib.request

import tasks as t

URL = "http://127.0.0.1:11434/api/"


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def ask(model, prompt, schema=None):
    body = {"model": model, "stream": False, "messages": [{"role": "user", "content": prompt}], "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 200}}
    if schema:
        body["format"] = schema
        body["options"]["num_predict"] = 600  # indented JSON needs more room than plain lines
    return post("chat", body)["message"]["content"]


def record(model, size=8):
    texts = [m for m, _ in t.MESSAGES]
    out = {"model": model, "server": json.load(urllib.request.urlopen(URL + "version"))["version"], "size": size}
    out["single"] = [ask(model, t.single_prompt(x)) for x in texts]
    out["single_again"] = [ask(model, t.single_prompt(x)) for x in texts]
    out["batches"] = [{"order": o[i:i + size], "answer": ask(model, t.batch_prompt([texts[k] for k in o[i:i + size]]))} for o in t.orders() for i in range(0, len(o), size)]
    # The same batches with a JSON schema that demands one label for every number.
    keys = [str(i) for i in range(1, size + 1)]
    schema = {"type": "object", "properties": {k: {"type": "string", "enum": list(t.LABELS)} for k in keys}, "required": keys}
    out["schema"] = [{"order": b["order"], "answer": ask(model, t.batch_prompt([texts[k] for k in b["order"]]), schema)} for b in out["batches"]]
    # One unclear message at the end of seven messages that all have the same label.
    out["unclear_single"] = [ask(model, t.single_prompt(x)) for x in t.UNCLEAR]
    out["unclear"] = []
    for label in t.LABELS:
        same = [m for m, g in t.MESSAGES if g == label]
        near = (same * 3)[:7]
        out["unclear"] += [{"neighbours": label, "message": i, "answer": ask(model, t.batch_prompt(near + [u]))} for i, u in enumerate(t.UNCLEAR)]
    return out


if __name__ == "__main__":
    for name in sys.argv[1:]:
        data = record(name)
        with open("recorded_" + re.sub(r"\W+", "_", name) + ".json", "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
        print(name, "done", flush=True)
