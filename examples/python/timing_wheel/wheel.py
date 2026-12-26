"""A deterministic model of a hashed timing wheel with one worker thread. Author: Sandeep Belgavi.

It follows the scheme Netty's HashedWheelTimer uses: a timer goes into slot floor(deadline / tick) mod slots with a round
counter, and the worker processes tick t at time (t + 1) * tick. Standard library only. Usage: python wheel.py [--vectors]
"""
import itertools
import json
import sys

DELAYS = [30, 210, 250, 290, 310, 350, 400, 1010, 1690]
DEFAULTS = {"tick": 100, "slots": 8, "block": 0, "cancelled": 0}


def simulate(tick=100, slots=8, block=0, cancelled=0):
    if slots not in (2, 4, 8, 16, 32, 64) or not 5 <= tick <= 500 or not 0 <= block <= 2000 or not 0 <= cancelled <= 4:
        raise ValueError("setting out of range")
    trace = [f"setup: tick {tick} ms, {slots} slots, the 210 ms callback blocks for {block} ms, cancelled timers {cancelled}; one turn of the wheel takes {tick * slots} ms"]
    wheel, live = [[] for _ in range(slots)], 0
    dead = DELAYS[len(DELAYS) - cancelled:] if cancelled else []
    for d in DELAYS:
        due = d // tick
        slot, rounds = due % slots, due // slots
        if d in dead:
            trace.append(f"cancel {d} ms: removed from slot {slot} before it fires")
            continue
        wheel[slot].append([d, rounds])
        live += 1
        trace.append(f"insert {d} ms: tick {due}, slot {slot}, rounds {rounds}")
    now, t, fired, looked, ticks = 0, 0, [], 0, 0
    while live:
        now = max(now, (t + 1) * tick)
        ticks += 1
        keep = []
        for entry in wheel[t % slots]:
            looked += 1
            if entry[1] > 0:
                entry[1] -= 1
                keep.append(entry)
                continue
            fired.append({"delay": entry[0], "fired": now, "late": now - entry[0]})
            trace.append(f"fire {entry[0]} ms at {now} ms, {now - entry[0]} ms late")
            live -= 1
            if entry[0] == 210:
                now += block
        wheel[t % slots] = keep
        t += 1
    late = [f["late"] for f in fired]
    worst = max(late)
    over = sum(x > tick for x in late)
    skipped = looked - len(fired)
    outcome = "a blocked worker delayed other timers" if over else "every timer fired within one tick"
    trace.append(f"result: worst lateness {worst} ms, {over} timers more than one tick late, {ticks} ticks, {looked} entries examined, {skipped} only to lower a round counter")
    return {"outcome": outcome, "bad": over > 0, "worst": worst, "over": over, "ticks": ticks, "looked": looked,
            "skipped": skipped, "fired": fired, "trace": trace}


def vectors():
    out = []
    for tick, slots, block, c in itertools.product((10, 50, 100, 170, 500), (2, 8, 64), (0, 90, 400), (0, 1, 3)):
        r = simulate(tick, slots, block, c)
        out.append([{"tick": tick, "slots": slots, "block": block, "cancelled": c},
                    [r["outcome"], r["worst"], r["over"], r["ticks"], r["looked"], r["skipped"], [f["late"] for f in r["fired"]]]])
    return out


if __name__ == "__main__":
    if "--vectors" in sys.argv:
        print(json.dumps(vectors()))
    else:
        for kw in ({}, {"tick": 20}, {"tick": 10}, {"tick": 500}, {"slots": 2}, {"slots": 64}, {"block": 400}, {"block": 90}, {"cancelled": 3}):
            r = simulate(**kw)
            print(kw or "defaults", "| worst", r["worst"], "| over one tick", r["over"], "| ticks", r["ticks"], "| examined", r["looked"], "| skipped", r["skipped"],
                  "| late", {f["delay"]: f["late"] for f in r["fired"]})
