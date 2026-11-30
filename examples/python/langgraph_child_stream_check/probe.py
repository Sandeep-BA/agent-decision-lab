"""Offline probe: which messages events reach a parent stream when a child graph runs inside a node.
Author: Sandeep Belgavi. Uses a fake chat model; no network or provider call.
"""
import json, sys
from importlib.metadata import version
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import StateGraph, MessagesState, START, END


def build(child_config):
    model = GenericFakeChatModel(messages=iter([AIMessage(content='refund approved for CASE-1042')] * 50))

    def draft(state):
        return {'messages': [model.invoke(state['messages'])]}

    child = StateGraph(MessagesState)
    child.add_node('draft', draft)
    child.add_edge(START, 'draft')
    child.add_edge('draft', END)
    child = child.compile()

    def delegate(state, config):
        cfg = None
        if child_config == 'own_thread_id':
            cfg = {'configurable': {'thread_id': 'child-run'}}
        elif child_config == 'own_checkpoint_ns':
            cfg = {'configurable': {'checkpoint_ns': 'child'}}
        out = child.invoke({'messages': [HumanMessage('draft a reply')]}, config=cfg) if cfg else child.invoke({'messages': [HumanMessage('draft a reply')]})
        return {'messages': [out['messages'][-1]]}

    parent_model = GenericFakeChatModel(messages=iter([AIMessage(content='sent to Geetha')] * 50))

    def reply(state):
        return {'messages': [parent_model.invoke(state['messages'])]}

    parent = StateGraph(MessagesState)
    parent.add_node('delegate', delegate)
    parent.add_node('reply', reply)
    parent.add_edge(START, 'delegate')
    parent.add_edge('delegate', 'reply')
    parent.add_edge('reply', END)
    return parent.compile()


def run(child_config, subgraphs):
    g = build(child_config)
    rows = []
    for item in g.stream({'messages': [HumanMessage('start')]}, stream_mode='messages', subgraphs=subgraphs):
        if subgraphs:
            ns, (msg, meta) = item
        else:
            ns, (msg, meta) = None, item
        rows.append({'ns': list(ns) if ns is not None else None, 'node': meta.get('langgraph_node'), 'type': type(msg).__name__, 'text': msg.content})
    tokens = [r for r in rows if r['type'] == 'AIMessageChunk' and r['node'] == 'draft']
    ptokens = [r for r in rows if r['type'] == 'AIMessageChunk' and r['node'] == 'reply']
    return {'child_config': child_config, 'subgraphs': subgraphs, 'events': len(rows), 'token_chunks': len(tokens),
            'token_namespaces': sorted({json.dumps(r['ns']) for r in tokens}),
            'parent_token_chunks': len(ptokens), 'parent_token_namespaces': sorted({json.dumps(r['ns']) for r in ptokens}),
            'nodes': sorted({str(r['node']) for r in rows}),
            'non_chunk_events': [(r['node'], r['type'], json.dumps(r['ns'])) for r in rows if r['type'] != 'AIMessageChunk']}


if __name__ == '__main__':
    out = {'langgraph': version('langgraph'), 'langchain_core': version('langchain-core'), 'python': sys.version.split()[0], 'cases': []}
    for cc in ('inherit', 'own_thread_id', 'own_checkpoint_ns'):
        for sg in (False, True):
            out['cases'].append(run(cc, sg))
    print(json.dumps(out, indent=1))
