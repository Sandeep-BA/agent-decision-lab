"""Pause refund intake mid-run, then drain. Author: Sandeep Belgavi."""
import json
from control import Store, Worker

store = Store()
workers = [Worker(f"w-0{i}", store) for i in range(1, 9)]
for w in workers:
    w.runs["r1"] = {"step": 0, "in_tool_call": w.name == "w-05", "blocked": w.name == "w-02", "models": []}
    w.at_step_boundary()
store.publish(intake={"refund": "paused", "exchange": "open", "address": "open"})
applied_now = [w.name for w in workers if w.at_step_boundary()]
lagging_after_publish = store.lagging()
workers[4].runs["r1"]["in_tool_call"] = False
workers[4].at_step_boundary()
store.publish(drain=True)
for _ in range(4):
    for w in workers:
        if w.at_step_boundary():
            for rid in list(w.runs):
                w.step(rid)
            w.at_step_boundary()
RESULT = {
    "lagging_after_publish": lagging_after_publish,
    "lagging_after_w05_step": [] if not store.lagging() else store.lagging(),
    "refund_intake_on_w01": workers[0].may_dequeue("refund"),
    "states": {w: a["state"] for w, a in sorted(store.acks.items())},
    "undrained": sorted(w for w, a in store.acks.items() if a["state"] != "drained"),
}

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
