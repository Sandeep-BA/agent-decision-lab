"""Author: Sandeep Belgavi. A model of a token cache receiving 401s, after anthropic 2.14.0 and 2.15.0.

2.14.0: a 401 clears the cache whenever a retry is configured (and not at all with max_retries=0).
2.15.0: a 401 clears the cache only if the cached token is the one that was rejected, retries or not.
Same rules as the interactive lab https://aicassindra.com/labs/security/token_cache_late_401.html.
"""


def run(version="2.14.0", inflight=3, gap=100, rtt=300, retries=2, rotate=True, followups=2):
    if version not in ("2.14.0", "2.15.0") or retries not in (0, 2) or inflight < 1 or rtt < 1:
        raise ValueError("unsupported input")
    state = {"minted": 1, "cached": "tok-1"}
    valid, revoked = set(), []

    def mint():
        state["minted"] += 1
        tok = f"tok-{state['minted']}"
        if rotate:
            revoked.extend(sorted(valid))
            valid.clear()
        valid.add(tok)
        return tok

    def get():
        if state["cached"] is None:
            state["cached"] = mint()
        return state["cached"]

    def reject(tok):
        if version == "2.14.0":
            if retries > 0:
                state["cached"] = None
        elif state["cached"] == tok:
            state["cached"] = None

    events = sorted([(i * gap, i + 1, "tok-1", 1) for i in range(inflight)])
    failed = succeeded = 0
    while events:
        t, req, tok, attempt = events.pop(0)
        if tok in valid:
            succeeded += 1
            continue
        reject(tok)
        if attempt == 1 and retries > 0:
            events.append((t + rtt, req, get(), 2))
            events.sort()
        else:
            failed += 1
    ok = 0
    for _ in range(followups):
        tok = get()
        if tok in valid:
            ok += 1
        else:
            reject(tok)
    return {"refreshes": state["minted"] - 1, "failed_to_caller": failed, "succeeded": succeeded,
            "fresh_tokens_revoked": len(revoked), "followups_ok": ok}


if __name__ == "__main__":
    import json
    for v in ("2.14.0", "2.15.0"):
        print(v, json.dumps(run(v)), json.dumps(run(v, inflight=1, retries=0)))
