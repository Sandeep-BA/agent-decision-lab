"""Check why a model stopped before parsing its output, then choose a recovery.

Author: Sandeep Belgavi. Companion to
https://aicassindra.com/blogs/llm/llm_output_limit_truncated_structured_output.html

Field names follow the provider SDK types checked on 2026-11-30: openai 3.60.0 (Chat Completions
finish_reason "length"; Responses status "incomplete" with incomplete_details.reason "max_output_tokens"),
anthropic 2.14.0 (stop_reason "max_tokens" or "model_context_window_exceeded"), google-genai 3.6.1
(finish_reason MAX_TOKENS, JSON field finishReason) and Ollama 0.40.18 (done_reason "length").
The fixtures are response-shaped dictionaries; no provider is called by this file.
"""
import json
import sys
from pathlib import Path


def stop_info(provider, resp):
    """Return (limit, text): limit is None, "output" (the max output tokens) or "context" (the context window)."""
    if provider == "openai_chat":
        c = resp["choices"][0]
        return ("output" if c["finish_reason"] == "length" else None), c["message"].get("content") or ""
    if provider == "openai_responses":
        text = "".join(p.get("text", "") for item in resp.get("output", []) for p in item.get("content", []))
        reason = (resp.get("incomplete_details") or {}).get("reason")
        return ("output" if resp["status"] == "incomplete" and reason == "max_output_tokens" else None), text
    if provider == "anthropic":
        text = "".join(b.get("text", "") for b in resp["content"] if b["type"] == "text")
        return {"max_tokens": "output", "model_context_window_exceeded": "context"}.get(resp["stop_reason"]), text
    if provider == "gemini":
        c = resp["candidates"][0]
        return ("output" if c["finishReason"] == "MAX_TOKENS" else None), "".join(p.get("text", "") for p in c["content"]["parts"])
    if provider == "ollama":
        return ("output" if resp.get("done_reason") == "length" else None), resp["message"]["content"]
    raise ValueError("unknown provider " + provider)


def decide(provider, resp, budget, cap, expected_items=None):
    """What to do with one response: parse it, retry with a larger budget, split the task, or fail."""
    limited, text = stop_info(provider, resp)
    if not limited:
        try:
            data = json.loads(text)
        except ValueError:
            return {"action": "fail", "why": "stopped normally but the text is not JSON"}
        n = len(data.get("lines", [])) if isinstance(data, dict) else None
        if expected_items is not None and n != expected_items:
            return {"action": "fail", "why": f"complete JSON with {n} of {expected_items} lines"}
        return {"action": "parse", "items": n}
    if limited == "context":
        return {"action": "split", "why": "the context window is full; a larger output budget cannot help"}
    if budget * 2 <= cap:
        return {"action": "retry", "budget": budget * 2, "why": "stopped on the output limit; never parse a cut-off object"}
    return {"action": "split", "why": f"stopped on the output limit and a doubled budget exceeds the cap of {cap}"}


def naive_repair(text):
    """What a lenient 'close the brackets' repair does: drop the unfinished tail, close open containers.
    Shown to demonstrate the danger: the result is valid JSON that silently lost data."""
    cut = max(text.rfind("},"), text.rfind("}\n"))
    body = text[: cut + 1] if cut >= 0 else text
    stack = []
    in_str = esc = False
    for ch in body:
        if in_str:
            esc = (ch == "\\") and not esc
            if ch == '"' and not esc:
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch in "[{":
            stack.append("]" if ch == "[" else "}")
        elif ch in "]}":
            stack.pop()
    return body + "".join(reversed(stack))


def main():
    fx = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
    out = {}
    for case in fx["cases"]:
        out[case["name"]] = decide(case["provider"], case["response"], case["budget"], case["cap"], case.get("expected_items"))
    repaired = naive_repair(fx["truncated_text"])
    out["naive_repair"] = {"valid_json": True, "lines_kept": len(json.loads(repaired)["lines"]), "lines_requested": 6}
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
