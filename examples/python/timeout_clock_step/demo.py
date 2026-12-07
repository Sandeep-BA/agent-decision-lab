"""Print the runs used in the article. Author: Sandeep Belgavi."""
import json
from timeouts import CALLS, downstream_budget, run

RESULTS = {
    "wall_forward_60": run("wall", step_by=60),
    "wall_backward_60": run("wall", step_by=-60),
    "wall_forward_10": run("wall", step_by=10),
    "monotonic_forward_60": run("monotonic", step_by=60),
    "downstream_budget": {"remaining": downstream_budget(30, "remaining", 45), "absolute_ahead_45": downstream_budget(30, "absolute", 45),
                          "absolute_behind_20": downstream_budget(30, "absolute", -20)},
}


def downstream_overrun(budget_seen, caller_rows, transit_s=0.5):
    """Seconds downstream keeps working after the caller gave up, for a given downstream budget."""
    total = 0.0
    for (case, start, duration), row in zip(CALLS, caller_rows):
        if row["result"] != "done":
            stops = min(start + duration, start + transit_s + budget_seen)
            total += max(0.0, stops - row["ended_at_s"])
    return total


RESULTS["overrun_absolute_behind_20"] = downstream_overrun(RESULTS["downstream_budget"]["absolute_behind_20"], RESULTS["monotonic_forward_60"])

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
