"""Make the system prompt explicit and detect a hidden default. Author: Sandeep Belgavi."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def with_system(messages, system):
    """Return messages that start with exactly one non-empty system message."""
    if not system.strip():
        raise ValueError("an empty system prompt is a decision for the template, not for you")
    if any(m["role"] == "system" for m in messages):
        raise ValueError("the caller already added a system message")
    return [{"role": "system", "content": system}, *messages]


def verdict(counts):
    """Compare prompt token counts for one fixed user message."""
    absent, empty = counts["no system message"], counts["empty system message"]
    if absent != empty:
        return f"a default prompt of about {absent - empty} tokens is added when the system message is missing"
    return "a missing and an empty system message give the same count"


def table(doc):
    out = {}
    for model, name, tokens, _ in doc["rows"]:
        out.setdefault(model, {})[name] = tokens
    return out


def main():
    doc = json.loads((HERE / "measured_ollama.json").read_text(encoding="utf-8"))
    print("Ollama", doc["ollama"])
    for model, counts in table(doc).items():
        print(model, "|", verdict(counts))
        for name, tokens in counts.items():
            print("  ", tokens, name)


if __name__ == "__main__":
    main()
