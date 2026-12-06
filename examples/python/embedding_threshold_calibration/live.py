"""Optional: re-embed the pairs with a local Ollama server. Author: Sandeep Belgavi."""
import json, math, os, urllib.request
from pairs import PAIRS, LABELS
from calibrate import calibrate, confusion

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
MODELS = {"nomic-embed-text": "clustering: ", "all-minilm": ""}


def embed(model, texts):
    body = json.dumps({"model": model, "input": texts, "truncate": False}).encode()
    req = urllib.request.Request(HOST + "/api/embed", body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["embeddings"]


def cos(u, v):
    dot = nu = nv = 0.0
    for x, y in zip(u, v):
        dot += x * y; nu += x * x; nv += y * y
    return dot / math.sqrt(nu * nv)


if __name__ == "__main__":
    for model, prefix in MODELS.items():
        vec = embed(model, [prefix + a for a, _ in PAIRS] + [prefix + b for _, b in PAIRS])
        scores = [round(cos(vec[i], vec[len(PAIRS) + i]), 4) for i in range(len(PAIRS))]
        t = calibrate(scores, LABELS)
        print(json.dumps({"model": model, "calibrated": t, **confusion(scores, LABELS, t)}))
