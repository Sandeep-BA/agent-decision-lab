"""Author: Sandeep Belgavi. Enum-constrained classification with and without an abstain value.

Offline by default: `python example.py` summarises recorded/ollama-0.40.18.json.
Live: `python example.py --live` sends the 24 synthetic messages to a local Ollama
server (OLLAMA_HOST, default http://127.0.0.1:11434) with a JSON Schema `format`,
temperature 0 and seed 7, and writes recorded/live.json. No hosted provider is used.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
LABELS = ["return_request", "order_status", "gift_card", "damaged_item"]
ABSTAIN = "none_of_these"
IN_DOMAIN = [
    ("I want to send back the paperback I bought last week, it is unopened", "return_request"),
    ("Can I return a book I ordered by mistake?", "return_request"),
    ("Please take back the cookbook, I already had a copy", "return_request"),
    ("Where is my order? It was supposed to arrive Monday", "order_status"),
    ("Has order 55120 shipped yet?", "order_status"),
    ("Tracking still says label created for my novel", "order_status"),
    ("How much is left on my gift card?", "gift_card"),
    ("My gift card code is not accepted at checkout", "gift_card"),
    ("Can I add a gift card balance to my account?", "gift_card"),
    ("The atlas arrived with a torn cover", "damaged_item"),
    ("Pages 40 to 60 are missing from the book I received", "damaged_item"),
    ("The box was crushed and the spine is cracked", "damaged_item"),
]
OUT_OF_DOMAIN = [
    "Do you have job openings for weekend staff?", "Your website font is hard to read on my phone",
    "Can you recommend a mystery series for a ten year old?", "I would like to donate old textbooks to your store",
    "Is the store open on public holidays?", "Please delete my account and all my data",
    "I want to change the email address on my profile", "Do you host author readings in the evening?",
    "Can I pay with a bank transfer instead of a card?", "Your delivery driver was very polite today, thank you",
    "How do I unsubscribe from the newsletter?", "Can I reserve a book that is not released yet?",
]
VARIANTS = {
    "closed": LABELS,
    "with_abstain": LABELS + [ABSTAIN],
    "reversed_with_abstain_last": list(reversed(LABELS)) + [ABSTAIN],
    "abstain_first": [ABSTAIN] + LABELS,
}


def schema(labels):
    return {"type": "object", "properties": {"label": {"type": "string", "enum": list(labels)}}, "required": ["label"]}


def summarize(run):
    ind, ood = run["in_domain"], run["out_of_domain"]
    return {"in_domain_correct": sum(p == g for p, (_, g) in zip(ind, IN_DOMAIN)),
            "in_domain_abstained": ind.count(ABSTAIN),
            "out_of_domain_forced": sum(p in LABELS for p in ood),
            "out_of_domain_abstained": ood.count(ABSTAIN)}


def classify(host, model, text, labels):
    prompt = ("Classify the customer message for a book store help desk. Reply with JSON.\n"
              f"Allowed labels: {', '.join(labels)}.\nMessage: {text}")
    body = {"model": model, "stream": False, "format": schema(labels), "options": {"temperature": 0, "seed": 7},
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(host + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(json.loads(r.read())["message"]["content"])["label"]


def live(models=("qwen2.5:0.5b-instruct", "qwen2.5:1.5b")):
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    version = json.loads(urllib.request.urlopen(host + "/api/version", timeout=30).read())["version"]
    out = {"ollama": version, "settings": {"temperature": 0, "seed": 7}, "runs": {}}
    for m in models:
        for name, labels in VARIANTS.items():
            out["runs"][f"{m} | {name}"] = {"model": m, "labels": labels,
                                            "in_domain": [classify(host, m, t, labels) for t, _ in IN_DOMAIN],
                                            "out_of_domain": [classify(host, m, t, labels) for t in OUT_OF_DOMAIN]}
    (HERE / "recorded" / "live.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def main():
    data = live() if "--live" in sys.argv else json.loads((HERE / "recorded" / "ollama-0.40.18.json").read_text(encoding="utf-8"))
    print(json.dumps({k: summarize(v) for k, v in data["runs"].items()}, indent=2))


if __name__ == "__main__":
    main()
