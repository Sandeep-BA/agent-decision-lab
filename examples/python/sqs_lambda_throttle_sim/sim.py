"""Tick model of an SQS queue feeding a Lambda function with reserved concurrency.

Author: Sandeep Belgavi. Synthetic and offline. This is a Python port of the model behind the
aicassindra.com lab "SQS to Lambda: throttles, receive counts and the DLQ" and returns the same
numbers for the same inputs. It is NOT a model of AWS internals: the poller growth and back-off
rates are assumptions you choose (AWS documents only the start of 5 concurrent batches, growth of
up to 300 concurrent invocations per minute and a ceiling of 1,250 per event source mapping).

One tick is one second. Per tick:
1. Invocations that have run `function_seconds` finish and their messages are deleted.
2. Throttled batches that have been invisible for `visibility_timeout` return to the queue.
3. Held (throttled) batches are retried, oldest first, while reserved concurrency is free.
4. Pollers receive new batches up to min(pollers, maximum concurrency or 1,250). Each receive
   increments a message's receive count; a message whose count already reached
   `max_receive_count` goes to the dead-letter queue instead of being received again.
5. Pollers grow by 5 while messages are queued; on a throttled tick the chosen back-off applies.
"""
from __future__ import annotations

BACKOFFS = ("halve", "minus_one", "none")

DEFAULTS = {
    "messages": 1500, "batch_size": 10, "function_seconds": 6, "reserved": 5,
    "max_concurrency": 0, "visibility_timeout": 30, "max_receive_count": 3, "backoff": "minus_one",
}


def _int(p: dict, name: str, lo: int, hi: int, step: int | None = None) -> int:
    v = p[name]
    if not isinstance(v, int) or isinstance(v, bool) or v < lo or v > hi:
        raise ValueError(f"{name} must be an integer from {lo} to {hi}")
    if step and (v - lo) % step:
        raise ValueError(f"{name} must be a multiple of {step}")
    return v


def validate(p: dict) -> dict:
    p = {**DEFAULTS, **p}
    _int(p, "messages", 50, 3000, 50)
    _int(p, "batch_size", 1, 10)
    _int(p, "function_seconds", 1, 60)
    _int(p, "reserved", 1, 200)
    _int(p, "max_concurrency", 0, 1000)
    _int(p, "visibility_timeout", 5, 900)
    _int(p, "max_receive_count", 1, 10)
    if p["backoff"] not in BACKOFFS:
        raise ValueError("backoff must be one of " + ", ".join(BACKOFFS))
    if p["max_concurrency"] == 1:
        raise ValueError("max_concurrency must be 0 (off) or from 2 to 1000")
    if p["visibility_timeout"] < p["function_seconds"]:
        raise ValueError("visibility_timeout must be at least function_seconds")
    return p


def simulate(params: dict | None = None) -> dict:
    p = validate(params or {})
    msgs = [{"id": i, "receives": 0, "visible_at": 0, "state": "queued"} for i in range(p["messages"])]
    pollers, running, held, t = 5, [], [], 0
    throttle_events = receives = processed = dlq = throttled_ticks = 0
    first_dlq = None
    warnings = []
    cap = p["max_concurrency"] or 1250
    if p["max_concurrency"] and p["max_concurrency"] > p["reserved"]:
        warnings.append(f"maximum concurrency {p['max_concurrency']} is above reserved concurrency {p['reserved']}")
    while t < 4000:
        done = [r for r in running if r["end"] <= t]
        running = [r for r in running if r["end"] > t]
        for r in done:
            for m in r["batch"]:
                m["state"] = "deleted"
                processed += 1
        expired = [h for h in held if t - h["received_at"] >= p["visibility_timeout"]]
        held = [h for h in held if t - h["received_at"] < p["visibility_timeout"]]
        for h in expired:
            for m in h["batch"]:
                m["state"], m["visible_at"] = "queued", t
        throttled = False
        held.sort(key=lambda h: h["received_at"])
        for h in list(held):
            if len(running) < p["reserved"]:
                running.append({"batch": h["batch"], "end": t + p["function_seconds"]})
                held.remove(h)
            else:
                throttled = True
                throttle_events += 1
        limit = min(pollers, cap)
        while len(running) + len(held) < limit:
            visible = [m for m in msgs if m["state"] == "queued" and m["visible_at"] <= t]
            if not visible:
                break
            batch = []
            for m in visible:
                if m["receives"] >= p["max_receive_count"]:
                    m["state"] = "dlq"
                    dlq += 1
                    if first_dlq is None:
                        first_dlq = t
                    continue
                m["receives"] += 1
                receives += 1
                m["state"] = "inflight"
                batch.append(m)
                if len(batch) == p["batch_size"]:
                    break
            if not batch:
                continue
            if len(running) < p["reserved"]:
                running.append({"batch": batch, "end": t + p["function_seconds"]})
            else:
                held.append({"batch": batch, "received_at": t})
                throttled = True
                throttle_events += 1
        if throttled:
            throttled_ticks += 1
        if any(m["state"] == "queued" for m in msgs):
            pollers += 5
        if throttled:
            if p["backoff"] == "halve":
                pollers //= 2
            elif p["backoff"] == "minus_one":
                pollers -= 1
        pollers = max(5, min(1250, pollers))
        if all(m["state"] in ("deleted", "dlq") for m in msgs):
            break
        t += 1
    outcome = "good_messages_dead_lettered" if dlq else "throttled_but_delivered" if throttle_events else "no_throttling"
    return {
        "outcome": outcome, "processed": processed, "dead_lettered": dlq, "receives": receives,
        "throttled_ticks": throttled_ticks, "drained_at": t, "first_dead_letter_at": first_dlq,
        "warnings": warnings,
    }
