"""Detect truncation in a local Ollama /api/embed endpoint. Author: Sandeep Belgavi.
Two inputs share filler text and differ only in a final sentence. An exact cosine of 1.0
with a capped token count means the end was cut. Synthetic text only."""
import json, math, os, urllib.error, urllib.request

URL = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/embed"
FILLER = ("The help desk logged a question about a book order and the reply described the usual return steps, "
          "the shipping window, the packing slip and how the refund appears on the original payment method. ")


def embed(model, inputs, truncate=True):
    body = json.dumps({"model": model, "input": inputs, "truncate": truncate}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"error": e.code}


def cos(a, b):
    dot = na = nb = 0.0
    for x, y in zip(a, b):
        dot += x * y; na += x * x; nb += y * y
    return dot / math.sqrt(na * nb)


def run(model, repeats):
    rows = []
    for n in repeats:
        a = FILLER * n + "Final note: Jenya asked for store credit instead of a refund."
        b = FILLER * n + "Final note: Geetha reported that the hardcover arrived with a torn spine."
        pair = embed(model, [a, b])
        single = embed(model, [a])
        strict = embed(model, [a], truncate=False)
        rows.append({"model": model, "filler_words": len((FILLER * n).split()), "tokens_counted_single_input": single.get("prompt_eval_count"),
                     "cosine_different_tails": round(cos(*pair["embeddings"]), 6), "truncate_false_error": "error" in strict})
    return rows


if __name__ == "__main__":
    print(json.dumps(run("all-minilm", (4, 6, 8, 12)) + run("nomic-embed-text", (32, 48, 64, 80)), indent=1))
