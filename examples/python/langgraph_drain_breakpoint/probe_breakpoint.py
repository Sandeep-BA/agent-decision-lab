"""Original probe: two subgraphs in one parent step; one stops at a static breakpoint while the other
requests a drain. Run against LangGraph 1.3.1 and 1.3.2. Author: Sandeep Belgavi.
Node names follow the Belgavi's Book Store example: a refund approval subgraph and a catalog re-index subgraph."""
import importlib.metadata as md, json, threading
from typing import TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import GraphDrained, GraphInterrupt
from langgraph.graph import START, StateGraph
from langgraph.runtime import Runtime, RunControl

class S(TypedDict, total=False):
    check_case: str
    issue_refund: str
    reindex_a: str
    reindex_b: str

runs = []
started = threading.Event()
def node(name, drain=False):
    def run(state: S, runtime: Runtime) -> S:
        runs.append(name)
        if name == "check_case":
            started.set()
        if drain:
            assert started.wait(5)
            runtime.control.request_drain("deploy")
        return {name: "done"}
    return run

refund = StateGraph(S)
refund.add_node("check_case", node("check_case")); refund.add_node("issue_refund", node("issue_refund"))
refund.add_edge(START, "check_case"); refund.add_edge("check_case", "issue_refund")
reindex = StateGraph(S)
reindex.add_node("reindex_a", node("reindex_a", drain=True)); reindex.add_node("reindex_b", node("reindex_b"))
reindex.add_edge(START, "reindex_a"); reindex.add_edge("reindex_a", "reindex_b")
parent = StateGraph(S)
parent.add_node("refund", refund.compile(interrupt_before=["issue_refund"]))
parent.add_node("reindex", reindex.compile())
parent.add_edge(START, "refund"); parent.add_edge(START, "reindex")
g = parent.compile(checkpointer=MemorySaver())
cfg = {"configurable": {"thread_id": "CASE-4471"}}

out = {"langgraph": md.version("langgraph")}
try:
    r = g.invoke({}, cfg, control=RunControl())
    out["first_call"] = "returned " + json.dumps(r, sort_keys=True)
except GraphDrained as e:
    out["first_call"] = "raised GraphDrained"
except GraphInterrupt as e:
    out["first_call"] = "raised GraphInterrupt"
out["after_first"] = sorted(runs)
out["next"] = sorted(g.get_state(cfg).next)
out["interrupts"] = len(g.get_state(cfg).interrupts) if hasattr(g.get_state(cfg), "interrupts") else None
# Supervisor policy used by servers that drain on deploy: a drained run is resumed automatically
# with invoke(None); an interrupted run waits for a person.
if out["first_call"] == "raised GraphDrained":
    out["supervisor"] = "auto-resumed with invoke(None)"
    g.invoke(None, cfg)
else:
    out["supervisor"] = "left waiting for approval"
out["after_supervisor"] = sorted(runs)
out["issue_refund_ran_without_approval"] = "issue_refund" in runs
out["reindex_a_runs"] = runs.count("reindex_a")
if "issue_refund" not in runs:
    g.invoke(None, cfg)  # the approver resumes
    out["after_approval"] = sorted(runs)
    out["reindex_a_runs_after_approval"] = runs.count("reindex_a")
print(json.dumps(out, indent=1))
