"""Compare message ids in LangGraph streamed updates, saved state and a replay, across versions.

Author: Sandeep Belgavi. Original probe for LangGraph pull request 9772 (released in langgraph 1.2.25 on
1 December 2026). A one-node graph answers a synthetic return request with a plain role/content dict,
as many custom nodes do. No model is called; the checkpointer is in memory. Ids are random UUIDs,
so the probe reports whether ids agree, not the ids themselves.
"""
import json
import sys
from importlib.metadata import version
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class State(TypedDict):
    messages: Annotated[list, add_messages]


def reply(state: State):
    return {"messages": [{"role": "assistant", "content": "Return CASE-4101 accepted"}]}


def build():
    g = StateGraph(State)
    g.add_node("reply", reply)
    g.add_edge(START, "reply")
    g.add_edge("reply", END)
    return g.compile(checkpointer=InMemorySaver())


def probe():
    graph = build()
    cfg = {"configurable": {"thread_id": "CASE-4101"}}
    streamed = []
    for chunk in graph.stream({"messages": [{"role": "user", "content": "Return my order"}]}, cfg, stream_mode="updates"):
        for update in chunk.values():
            streamed += [m.get("id") if isinstance(m, dict) else m.id for m in update["messages"]]
    saved = [m.id for m in graph.get_state(cfg).values["messages"]]
    input_checkpoint = list(graph.get_state_history(cfg))[-1]
    graph.invoke(None, input_checkpoint.config)
    replayed = [m.id for m in graph.get_state(cfg).values["messages"]]
    return {
        "langgraph": version("langgraph"),
        "streamed_reply_has_id": streamed[0] is not None,
        "streamed_reply_id_equals_saved": streamed[0] == saved[1],
        "user_id_kept_on_replay": saved[0] == replayed[0],
        "reply_id_kept_on_replay": saved[1] == replayed[1],
    }


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
    sys.exit(0)
