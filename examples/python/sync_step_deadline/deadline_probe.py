"""What a step deadline does to sync and async LangGraph nodes.

Author: Sandeep Belgavi. Companion to the aicassindra.com guide on LangGraph 1.3.4 and step_timeout.

Each scenario builds a one-node graph for a Belgavi's Book Store help-desk case. The node "drafts a reply"
by sleeping for WORK seconds and then records that it finished. The graph runs with step_timeout=DEADLINE.
For every scenario the probe reports when the caller got control back, what it got, and whether the node
finished its work anyway (the side effect a deadline is supposed to prevent).

No model is called. Timings are wall-clock and vary by a few milliseconds between runs.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import threading
import time
import warnings
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

WORK = 1.0       # seconds the node needs
DEADLINE = 0.25  # step_timeout given to the graph


class CaseState(TypedDict, total=False):
    case_id: str
    draft: str


def build(node, deadline: float = DEADLINE):
    g = StateGraph(CaseState)
    g.add_node('draft_reply', node)
    g.add_edge(START, 'draft_reply')
    g.add_edge('draft_reply', END)
    app = g.compile()
    app.step_timeout = deadline
    return app


def make_sync_node(log: list, work: float):
    def draft_reply(state: CaseState) -> CaseState:
        time.sleep(work)
        log.append(('finished', time.monotonic()))
        return {'draft': 'reply for ' + state['case_id']}
    return draft_reply


def make_async_node(log: list, work: float):
    async def draft_reply(state: CaseState) -> CaseState:
        await asyncio.sleep(work)
        log.append(('finished', time.monotonic()))
        return {'draft': 'reply for ' + state['case_id']}
    return draft_reply


def _outcome(call, log, t0, settle: float):
    caught = []
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:
            result = call()
            outcome = 'returned ' + str(result.get('draft'))
        except BaseException as exc:  # TimeoutError and asyncio.TimeoutError
            outcome = type(exc).__name__
        returned_at = time.monotonic() - t0
        caught = [type(x.message).__name__ for x in w]
    # Give a node that is still running a chance to finish before we look at the log.
    time.sleep(settle)
    finished = [round(t - t0, 2) for kind, t in log if kind == 'finished']
    return {'caller_back_s': round(returned_at, 2), 'outcome': outcome,
            'node_finished_at_s': finished[0] if finished else None, 'warnings': caught}


def run_scenario(name: str, work: float = WORK, deadline: float = DEADLINE) -> dict:
    log: list = []
    state = {'case_id': 'CASE-4102'}
    t0 = time.monotonic()
    if name == 'invoke_sync_node':
        app = build(make_sync_node(log, work), deadline)
        res = _outcome(lambda: app.invoke(state), log, t0, work + 0.3)
    elif name in ('ainvoke_sync_node', 'ainvoke_async_node'):
        factory = make_sync_node if name == 'ainvoke_sync_node' else make_async_node
        app = build(factory(log, work), deadline)
        raised: list = []

        async def call():
            try:
                return await app.ainvoke(state)
            except BaseException:
                # The moment the awaiting coroutine sees the error, before asyncio.run() tears the loop down.
                raised.append(time.monotonic() - t0)
                raise

        res = _outcome(lambda: asyncio.run(call()), log, t0, work + 0.3)
        res['await_raised_s'] = round(raised[0], 2) if raised else None
    else:
        raise ValueError(name)
    res['scenario'] = name
    res['threads_alive_after'] = threading.active_count()
    return res


SCENARIOS = ('invoke_sync_node', 'ainvoke_sync_node', 'ainvoke_async_node')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    rows = [run_scenario(s) for s in SCENARIOS]
    if args.json:
        print(json.dumps(rows, indent=1))
        return
    for r in rows:
        print(f"{r['scenario']:<20} await_raised={r.get('await_raised_s', '-')} caller_back={r['caller_back_s']:.2f}s "
              f"outcome={r['outcome']:<14} node_finished={r['node_finished_at_s']} "
              f"warnings={','.join(r['warnings']) or '-'}")


if __name__ == '__main__':
    main()
