"""Probe stale interrupt answers on langgraph 1.2.19 versus 1.2.20. Author: Sandeep Belgavi.
Run with each venv's python. Prints one JSON object per scenario."""
import json, operator
from importlib.metadata import version
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

STRICT = '__pregel_strict_resume'


class S(TypedDict):
    log: Annotated[list, operator.add]


def two_questions(state):
    a = interrupt({'q': 'Approve refund for CASE-1042?'})
    b = interrupt({'q': 'Send the apology email for CASE-1042?'})
    return {'log': [f'refund={a}', f'email={b}']}


def ask_one(name):
    def node(state):
        return {'log': [f'{name}={interrupt({"q": name})}']}
    return node


def g_sequential():
    g = StateGraph(S); g.add_node('review', two_questions); g.add_edge(START, 'review'); g.add_edge('review', END)
    return g.compile(checkpointer=InMemorySaver())


def g_parallel():
    g = StateGraph(S)
    g.add_node('refund', ask_one('refund')); g.add_node('email', ask_one('email'))
    g.add_edge(START, 'refund'); g.add_edge(START, 'email'); g.add_edge('refund', END); g.add_edge('email', END)
    return g.compile(checkpointer=InMemorySaver())


def pending(graph, cfg):
    return [(i.id, i.value['q']) for t in graph.get_state(cfg).tasks for i in t.interrupts]


def step(graph, arg, cfg):
    try:
        out = graph.invoke(arg, cfg)
        return {'ok': True, 'interrupts': [i.value['q'] for i in out.get('__interrupt__', [])], 'log': out.get('log', [])}
    except Exception as e:
        return {'ok': False, 'error': type(e).__name__, 'reason': getattr(e, 'reason', None), 'msg': str(e).splitlines()[0][:160]}


def run(strict):
    res = {}
    extra = {STRICT: True} if strict else {}
    # 1. answer the first question, then retry the same answer (client retry after a lost reply)
    g = g_sequential(); cfg = {'configurable': {'thread_id': 't1', **extra}}
    step(g, {'log': []}, cfg)
    p1 = pending(g, cfg); first_id = p1[0][0]
    r1 = step(g, Command(resume={first_id: 'yes'}), cfg)
    p2 = pending(g, cfg)
    r2 = step(g, Command(resume={first_id: 'yes'}), cfg)
    p3 = pending(g, cfg)
    res['retry_first_answer'] = {'first_id': first_id[:8], 'second_id': p2[0][0][:8] if p2 else None, 'ids_equal': bool(p2) and p2[0][0] == first_id,
                                 'after_first': r1, 'after_retry': r2, 'pending_after_retry': [q for _, q in p3]}
    # 2. empty map
    g = g_sequential(); cfg = {'configurable': {'thread_id': 't2', **extra}}
    step(g, {'log': []}, cfg)
    res['empty_map'] = step(g, Command(resume={}), cfg)
    # 3. one bare value while two interrupts are pending
    g = g_parallel(); cfg = {'configurable': {'thread_id': 't3', **extra}}
    step(g, {'log': []}, cfg)
    res['bare_value_two_pending'] = step(g, Command(resume='yes'), cfg)
    # 4. unknown id
    g = g_sequential(); cfg = {'configurable': {'thread_id': 't4', **extra}}
    step(g, {'log': []}, cfg)
    res['unknown_id'] = step(g, Command(resume={'0' * 32: 'yes'}), cfg)
    res['unknown_id']['pending_after'] = [q for _, q in pending(g, cfg)]
    return res


print(json.dumps({'langgraph': version('langgraph'), 'lenient': run(False), 'strict': run(True)}, indent=1))
