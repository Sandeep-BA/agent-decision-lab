"""Transfer progress reporter and watchdog model. Author: Sandeep Belgavi."""
PRESETS = {"model": [("base", 40, 3.1, 4), ("weights", 3800, 60.1, 340), ("config", 15, 1.5, 2)],
           "small": [("base", 40, 3.1, 4), ("app", 220, 12.1, 20), ("config", 15, 1.5, 2)]}


def simulate(version="2.4.2", layers="model", gap_ms=50, poll_ms=300, timeout_s=300):
    fixed = version == "2.4.3"
    L, prev = [], 0
    for name, mb, dl, un in PRESETS[layers]:
        d = {"name": name, "mb": mb, "dl_end": round(dl * 1000), "state": "added", "progress": 0.0, "tracked": False, "noted": False}
        d["un_start"] = max(d["dl_end"] + gap_ms, prev); d["un_end"] = d["un_start"] + round(un * 1000); prev = d["un_end"]
        L.append(d)
    end, timeout = prev, timeout_s * 1000
    report = min(10000, timeout / 2) if timeout else 0
    st = {"active": 0, "bytes": 0.0, "last_bytes": 0.0, "last_seen": 0, "missed": 0, "last_bytes_at": 0}

    def handle(t, l, ev, prog):
        if ev == "downloading":
            if not l["tracked"]:
                l["tracked"] = True; st["active"] += 1
            if prog - l["progress"] > 0:
                st["bytes"] += prog - l["progress"]; st["last_bytes_at"] = t
            l["progress"] = prog
            return
        if ev == "complete" or fixed:
            if l["tracked"]:
                if prog - l["progress"] > 0:
                    st["bytes"] += prog - l["progress"]; st["last_bytes_at"] = t
                l["tracked"] = False; st["active"] -= 1
            return
        if l["tracked"] and not l["noted"]:
            l["noted"] = True; st["missed"] += 1

    events = [("poll", t) for t in range(poll_ms, end + poll_ms + 1, poll_ms)]
    if timeout:
        t = report
        while t <= end + report:
            events.append(("check", t)); t += report
    for l in L:
        events += [("dl_end", l["dl_end"], l), ("un_start", l["un_start"], l)]
    order = {"dl_end": 0, "un_start": 1, "poll": 3, "check": 4}
    events.sort(key=lambda e: (e[1], order[e[0]]))
    cancelled = None
    for ev in events:
        kind, t = ev[0], ev[1]
        if t > end:
            break
        if kind == "un_start":
            ev[2]["state"] = "extracting"
        elif kind == "poll":
            for x in L:
                if x["state"] in ("added", "inprogress"):
                    if t < x["dl_end"]:
                        prog = round(x["mb"] * t / x["dl_end"] * 10) / 10
                        if prog > x["progress"]:
                            x["state"] = "inprogress"; handle(t, x, "downloading", prog)
                    else:
                        handle(t, x, "complete", x["mb"]); x["state"] = "complete"
                elif x["state"] == "extracting":
                    done = t >= x["un_end"]
                    prog = x["mb"] if done else round(x["mb"] * (t - x["un_start"]) / (x["un_end"] - x["un_start"]) * 10) / 10
                    handle(t, x, "extracted" if done else "extracting", prog)
                    if done:
                        x["state"] = "extracted"
        elif kind == "check":
            if st["active"] == 0 or st["bytes"] > st["last_bytes"]:
                st["last_bytes"], st["last_seen"] = st["bytes"], t
            elif t - st["last_seen"] > timeout:
                cancelled = t; break
    outcome = "cancelled_no_progress" if cancelled is not None else ("pulled_with_leaked_counter" if st["active"] else "pulled")
    return {"outcome": outcome, "finished_at_s": end / 1000, "cancelled_at_s": None if cancelled is None else cancelled / 1000,
            "missed_events": st["missed"], "active_at_end": st["active"], "report_interval_s": report / 1000, "last_bytes_at_s": st["last_bytes_at"] / 1000}
