"""Does a durability="async" LangGraph run keep calling nodes after a checkpoint save fails?

Author: Sandeep Belgavi. Original teaching code. Synthetic four-node refund graph for a
Belgavi's Book Store help-desk case; nodes only record their names. No model provider is called.

    python failed_save.py                      # all scenarios, JSON to stdout
"""
import asyncio
import importlib.metadata as md
import json
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

NODES = ['lookup_order', 'draft_refund', 'issue_refund', 'notify_customer']


class FlakySaver(InMemorySaver):
    """InMemorySaver that fails its Nth aput call after a short delay, like a dropped connection."""

    def __init__(self, fail_on):
        super().__init__()
        self.fail_on = fail_on
        self.calls = 0
        self.put_steps = []
        self.failed = asyncio.Event()

    async def aput(self, config, checkpoint, metadata, new_versions):
        self.calls += 1
        self.put_steps.append(metadata.get('step'))
        if self.calls == self.fail_on:
            await asyncio.sleep(0.01)
            self.failed.set()
            raise ConnectionError(f"save {self.calls} failed")
        return await super().aput(config, checkpoint, metadata, new_versions)


class State(TypedDict):
    steps: list


async def run(fail_on=2, wait_for_failure=True, durability='async'):
    """Run the graph once. When wait_for_failure is true, draft_refund returns only after the save failed."""
    saver = FlakySaver(fail_on)
    ran = []

    def node(name):
        async def fn(state: State):
            if wait_for_failure and name == 'draft_refund':
                try:
                    await asyncio.wait_for(saver.failed.wait(), 2)
                except asyncio.TimeoutError:
                    pass   # sync durability: the failed save already stopped the run
            ran.append(name)
            return {'steps': state['steps'] + [name]}
        return fn

    g = StateGraph(State)
    for n in NODES:
        g.add_node(n, node(n))
    g.add_edge(START, NODES[0])
    for a, b in zip(NODES, NODES[1:]):
        g.add_edge(a, b)
    g.add_edge(NODES[-1], END)
    app = g.compile(checkpointer=saver)
    cfg = {'configurable': {'thread_id': 'CASE-4107'}}
    error = None
    try:
        await app.ainvoke({'steps': []}, cfg, durability=durability)
    except Exception as e:  # noqa: BLE001 - the probe reports whatever surfaces
        error = f'{type(e).__name__}: {e}'
    return {'durability': durability, 'fail_on_put': fail_on, 'wait_for_failure': wait_for_failure,
            'nodes_ran': ran, 'error': error, 'aput_calls': saver.calls, 'put_steps': saver.put_steps,
            'saved_checkpoint_steps': sorted(c.metadata.get('step') for c in saver.list(cfg))}


SCENARIOS = [
    ('async, failure known before draft_refund ends', dict(fail_on=2, wait_for_failure=True, durability='async')),
    ('async, failure known after all nodes', dict(fail_on=2, wait_for_failure=False, durability='async')),
    ('sync, step-0 save fails', dict(fail_on=2, wait_for_failure=False, durability='sync')),
]


def main():
    out = {'langgraph': md.version('langgraph'), 'langgraph-checkpoint': md.version('langgraph-checkpoint'),
           'scenarios': {name: asyncio.run(run(**kw)) for name, kw in SCENARIOS}}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
