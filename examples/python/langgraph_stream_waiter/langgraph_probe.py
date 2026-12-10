"""Does sync stream() with max_concurrency hang or lose a worker? Author: Sandeep Belgavi.

No model is called. One node writes custom stream output; a second graph runs
three parallel nodes that each sleep 0.5 s, to see how many run at once.
"""
import importlib.metadata as md
import operator
import threading
import time
from typing import Annotated, TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph


class S(TypedDict):
    log: Annotated[list, operator.add]


def lookup(state: S):
    get_stream_writer()({"progress": "looked up CASE-4127"})
    return {"log": ["lookup"]}


def single_graph():
    g = StateGraph(S)
    g.add_node("lookup", lookup)
    g.add_edge(START, "lookup")
    g.add_edge("lookup", END)
    return g.compile()


def parallel_graph(starts):
    g = StateGraph(S)

    def make(name):
        def node(state: S):
            starts.append((name, time.perf_counter()))
            get_stream_writer()({"started": name})
            time.sleep(0.5)
            return {"log": [name]}
        return node

    for name in ("stock", "price", "history"):
        g.add_node(name, make(name))
        g.add_edge(START, name)
        g.add_edge(name, END)
    return g.compile()


def run(graph, mode, max_concurrency, timeout=8.0):
    chunks, err = [], []

    def target():
        try:
            for c in graph.stream({"log": []}, {"max_concurrency": max_concurrency}, stream_mode=mode):
                chunks.append(c)
        except Exception as e:  # pragma: no cover - reported in output
            err.append(repr(e))

    t = threading.Thread(target=target, daemon=True)
    t0 = time.perf_counter()
    t.start()
    t.join(timeout)
    return {"finished": not t.is_alive(), "seconds": round(time.perf_counter() - t0, 2), "chunks": len(chunks), "error": err}


if __name__ == "__main__":
    print("langgraph", md.version("langgraph"))
    for mode in ("updates", "custom"):
        print("single node, max_concurrency=1, stream_mode=%s:" % mode, run(single_graph(), mode, 1))
    for mc in (2, 3):
        starts = []
        r = run(parallel_graph(starts), "custom", mc)
        first = min(s for _, s in starts) if starts else 0
        r["start_offsets"] = sorted(round(s - first, 2) for _, s in starts)
        print("three 0.5 s nodes, max_concurrency=%d, stream_mode=custom:" % mc, r)
