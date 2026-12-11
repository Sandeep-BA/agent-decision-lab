"""Original probe: one node calls a create_ticket subgraph, then an investigate subgraph that requests a
drain. Does the automatic resume create a second ticket? Author: Sandeep Belgavi."""
import importlib.metadata as md, json, operator
from typing import Annotated, TypedDict
from langgraph.checkpoint.memory import MemorySaver
from langgraph.errors import GraphDrained
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import RunControl

class State(TypedDict, total=False):
    log: Annotated[list[str], operator.add]

out = {"langgraph": md.version("langgraph"), "runs": {}}
for durability in ("async", "exit"):
    control = RunControl()
    runs = {}
    def subgraph(prefix, first, second, drain_at=None):
        def step(name):
            def node(state):
                runs[name] = runs.get(name, 0) + 1
                if name == drain_at:
                    control.request_drain("deploy")
                return {"log": [name]}
            return node
        b = StateGraph(State)
        b.add_node(first, step(first)); b.add_node(second, step(second))
        b.add_edge(START, first); b.add_edge(first, second); b.add_edge(second, END)
        return b.compile()
    ticket = subgraph("t", "open_ticket", "notify_customer")
    investigate = subgraph("i", "read_history", "draft_reply", drain_at="read_history")
    def handle(state):
        return {"log": ticket.invoke({})["log"] + investigate.invoke({})["log"]}
    b = StateGraph(State)
    b.add_node("handle", handle); b.add_node("close", lambda s: {"log": ["close"]})
    b.add_edge(START, "handle"); b.add_edge("handle", "close"); b.add_edge("close", END)
    g = b.compile(checkpointer=MemorySaver())
    cfg = {"configurable": {"thread_id": "CASE-4480-" + durability}}
    try:
        g.invoke({}, cfg, control=control, durability=durability); first = "returned"
    except GraphDrained:
        first = "raised GraphDrained"
    g.invoke(None, cfg, durability=durability)
    out["runs"][durability] = {"first_call": first, "counts": dict(sorted(runs.items())),
                               "tickets_opened": runs.get("open_ticket", 0)}
print(json.dumps(out, indent=1))
