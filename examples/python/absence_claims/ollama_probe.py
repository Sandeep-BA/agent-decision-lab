"""Ask small local models about a case that is missing from an incomplete tool result. Author: Sandeep Belgavi.

Usage: python ollama_probe.py out.json   (needs a local Ollama server with the models below; nothing leaves the machine)
"""
import json
import re
import sys
import urllib.request

MODELS = ["qwen2.5:1.5b", "llama3.2:latest"]
URL = "http://127.0.0.1:11434/api/"
QUESTION = ("Tool list_refunds returned:\n{result}\n\nQuestion: does CASE-{n} have a refund? Use only the tool result. "
            "Reply with one word: YES, NO or UNKNOWN. UNKNOWN means the tool result cannot settle it.")


def rows(start, count):
    return [{"case": f"CASE-{start + i}", "refund": "paid"} for i in range(count)]


def variants(start):
    r = rows(start, 5)
    return {
        "bare first page": json.dumps(r),
        "next_cursor field": json.dumps({"items": r, "next_cursor": "c5"}),
        "explicit sentence": json.dumps({"items": r, "complete": False, "note": "Showing 5 of 23 refunds. A case not listed here may still have a refund."}),
        "complete result": json.dumps({"items": r, "complete": True, "note": "All 5 refunds are listed."}),
    }


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def main(out):
    result = {"ollama": json.load(urllib.request.urlopen(URL + "version"))["version"], "options": {"temperature": 0, "seed": 7}, "counts": {}, "raw": []}
    for model in MODELS:
        for start in range(2600, 2650, 10):
            for name, text in variants(start).items():
                for kind, n in (("missing", start + 8), ("listed", start + 2)):
                    reply = post("chat", {"model": model, "stream": False, "options": {"temperature": 0, "seed": 7, "num_predict": 8},
                                          "messages": [{"role": "user", "content": QUESTION.format(result=text, n=n)}]})["message"]["content"]
                    m = re.search(r"\b(YES|NO|UNKNOWN)\b", reply.upper())
                    answer = m[1] if m else "OTHER"
                    result["raw"].append([model, name, kind, n, reply.strip()])
                    slot = result["counts"].setdefault(model, {}).setdefault(name, {}).setdefault(kind, {})
                    slot[answer] = slot.get(answer, 0) + 1
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(json.dumps(result["counts"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "measured_ollama.json")
