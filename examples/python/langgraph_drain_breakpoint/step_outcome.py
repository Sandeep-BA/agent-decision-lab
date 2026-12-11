"""How one superstep's task results combine into one run outcome. Author: Sandeep Belgavi.
A framework-free model of the precedence LangGraph 1.3.2 applies: errors, then interrupts, then drains."""
PRECEDENCE_1_3_2 = ("error", "interrupt", "drain", "done")
PRECEDENCE_1_3_1 = ("error", "drain", "interrupt", "done")   # observed: drain beside a breakpoint won

def step_outcome(task_results, precedence=PRECEDENCE_1_3_2):
    for kind in precedence:
        if kind in task_results:
            return kind
    return "done"

def supervisor(outcome):
    """Servers that drain on deploy resume a drained run automatically; an interrupt waits for a person."""
    return {"drain": "resume automatically with invoke(None)", "interrupt": "wait for approval",
            "error": "stop and report", "done": "continue"}[outcome]

if __name__ == "__main__":
    import json
    step = ["interrupt", "drain"]   # refund subgraph at its breakpoint, reindex subgraph draining
    print(json.dumps({"1.3.1": supervisor(step_outcome(step, PRECEDENCE_1_3_1)),
                      "1.3.2": supervisor(step_outcome(step))}))
