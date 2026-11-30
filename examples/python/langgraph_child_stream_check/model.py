"""Which streamed messages events reach a caller when a LangGraph child graph runs inside a node, and how a consumer files them.

Author: Sandeep Belgavi. Original teaching model; no LangGraph import, no model call.

The delivery table is the measured result of probe.py (recorded/langgraph-*.json, LangGraph 1.2.18 to
1.2.22 resolved with packages available on 15 November 2026): a parent graph whose node 'delegate' invokes a
child graph (node 'draft', a fake chat model emitting token chunks), followed by the parent's own node
'reply' (another fake chat model). The child is invoked with the caller's config ('inherit'), with its own
thread_id, or with its own checkpoint_ns. The consumer then files each event in the parent bubble or the
child panel, by namespace or by node metadata.
The browser lab ports this file line for line; lab_expected.json pins both to the same output.
"""

MODEL_VERSION = '2026-11-15.1'
RELEASES = ('1.2.18', '1.2.19-1.2.21', '1.2.22')
CHILD_CONFIGS = ('inherit', 'own_thread_id', 'own_checkpoint_ns')
CONSUMERS = ('namespace', 'node_metadata')
CHILD_NODES = ('draft',)
TRACE_LIMIT = 40
LIMITS = ('The delivery table covers one shape that was measured: a child graph invoked synchronously inside one parent node, '
          'stream_mode messages, Python, LangGraph 1.2.18 to 1.2.22. Other stream modes (updates, custom), async streaming, '
          'nested children, Send tasks, @task calls and push_message follow other rules in the release notes and are not modelled. '
          'Task ids in namespaces are shown as <task-id>.')


def delivery(release, child_config, subgraphs):
    """Return (child_chunks_delivered, child_namespace) from the measured table. Namespace None means a 2-tuple
    stream item without a namespace (subgraphs=False); () is the root namespace."""
    if child_config == 'inherit':
        return (True, ('delegate:<task-id>',)) if subgraphs else (False, None)
    if release == '1.2.18':
        return True, (() if subgraphs else None)
    if release == '1.2.19-1.2.21':
        return False, None
    return (True, ()) if subgraphs else (False, None)


def validate(p):
    for k in ('child_tokens', 'parent_tokens'):
        if not isinstance(p.get(k), int) or isinstance(p.get(k), bool):
            raise ValueError(k + ' must be a whole number')
        if not 0 <= p[k] <= 40:
            raise ValueError(k + ' must be between 0 and 40')
    if p.get('release') not in RELEASES:
        raise ValueError('release must be one of ' + ', '.join(RELEASES))
    if p.get('child_config') not in CHILD_CONFIGS:
        raise ValueError('child_config must be inherit, own_thread_id or own_checkpoint_ns')
    if p.get('subgraphs') not in ('yes', 'no'):
        raise ValueError('subgraphs must be yes or no')
    if p.get('consumer') not in CONSUMERS:
        raise ValueError('consumer must be namespace or node_metadata')


def ns_text(ns):
    if ns is None:
        return 'no namespace'
    return '()' if ns == () else '(' + ', '.join(repr(x) for x in ns) + ',)'


def file_event(consumer, node, ns):
    if consumer == 'node_metadata':
        return 'child panel' if node in CHILD_NODES else 'parent bubble'
    return 'child panel' if ns else 'parent bubble'


def run(p):
    validate(p)
    sub = p['subgraphs'] == 'yes'
    delivered, child_ns = delivery(p['release'], p['child_config'], sub)
    parent_ns = () if sub else None
    events = []
    if delivered:
        for i in range(p['child_tokens']):
            events.append({'source': 'child', 'node': 'draft', 'kind': 'token chunk', 'index': i + 1, 'ns': child_ns})
    elif p['child_tokens'] > 0:
        # The delegate node returns the child's last message; the stream emits it whole only when its chunks
        # did not reach this stream (measured in every case).
        events.append({'source': 'child', 'node': 'delegate', 'kind': 'whole message from delegate', 'index': 1, 'ns': parent_ns})
    for i in range(p['parent_tokens']):
        events.append({'source': 'parent', 'node': 'reply', 'kind': 'token chunk', 'index': i + 1, 'ns': parent_ns})
    counts = {'child_chunks_delivered': 0, 'child_chunks_in_child_panel': 0, 'child_chunks_in_parent_bubble': 0,
              'child_whole_messages': 0, 'parent_chunks_delivered': 0, 'parent_chunks_misfiled': 0}
    trace = []
    for e in events:
        where = file_event(p['consumer'], e['node'], e['ns'])
        if e['source'] == 'child' and e['kind'] == 'token chunk':
            counts['child_chunks_delivered'] += 1
            counts['child_chunks_in_child_panel' if where == 'child panel' else 'child_chunks_in_parent_bubble'] += 1
            ok = where == 'child panel'
        elif e['source'] == 'child':
            counts['child_whole_messages'] += 1
            ok = True
        else:
            counts['parent_chunks_delivered'] += 1
            ok = where == 'parent bubble'
            if not ok:
                counts['parent_chunks_misfiled'] += 1
        if len(trace) < TRACE_LIMIT:
            trace.append({'step': len(trace) + 1, 'event': f"{e['source']} node '{e['node']}' {e['kind']} {e['index']}",
                          'namespace': ns_text(e['ns']), 'filed_in': where, 'correct': ok})
    leak = (not sub) and counts['child_chunks_delivered'] > 0
    expected_child = p['child_tokens'] if sub else 0
    problems = []
    if sub and counts['child_chunks_delivered'] < p['child_tokens']:
        problems.append(f"subgraphs=True asked for the child's events but {p['child_tokens'] - counts['child_chunks_delivered']} of {p['child_tokens']} child chunks never arrived")
    if leak:
        problems.append(f"subgraphs=False but {counts['child_chunks_delivered']} child chunks arrived as the caller's own")
    if counts['child_chunks_in_parent_bubble'] and sub:
        problems.append(f"{counts['child_chunks_in_parent_bubble']} child chunks were filed in the parent bubble")
    metrics = {
        'release': p['release'], 'child_config': p['child_config'], 'subgraphs': p['subgraphs'], 'consumer': p['consumer'],
        'final_result_check': 'pass',
        'stream_contract_check': 'pass' if not problems else 'fail',
        'events_delivered': len(events),
        'child_chunks_expected': expected_child,
        **counts,
        'child_namespace': ns_text(child_ns) if delivered else 'not delivered',
        'leaked_into_caller_stream': leak,
    }
    rows = [
        {'event_class': 'child token chunks', 'delivered': counts['child_chunks_delivered'], 'namespace': ns_text(child_ns) if delivered else '-',
         'filed_correctly': counts['child_chunks_in_child_panel'], 'filed_wrongly': counts['child_chunks_in_parent_bubble']},
        {'event_class': 'whole child message from delegate', 'delivered': counts['child_whole_messages'], 'namespace': ns_text(parent_ns) if counts['child_whole_messages'] else '-',
         'filed_correctly': counts['child_whole_messages'], 'filed_wrongly': 0},
        {'event_class': 'parent token chunks', 'delivered': counts['parent_chunks_delivered'], 'namespace': ns_text(parent_ns) if p['parent_tokens'] else '-',
         'filed_correctly': counts['parent_chunks_delivered'] - counts['parent_chunks_misfiled'], 'filed_wrongly': counts['parent_chunks_misfiled']},
    ]
    return {'model_version': MODEL_VERSION, 'rows': rows, 'metrics': metrics, 'problems': problems, 'trace': trace, 'limits': LIMITS}


BASE = {'release': '1.2.22', 'child_config': 'own_thread_id', 'subgraphs': 'yes', 'consumer': 'namespace', 'child_tokens': 7, 'parent_tokens': 5}
PRESETS = {
    'fixed_release_namespace_consumer': {},
    'fixed_release_node_consumer': {'consumer': 'node_metadata'},
    'regression_own_thread_id': {'release': '1.2.19-1.2.21'},
    'regression_inherit_control': {'release': '1.2.19-1.2.21', 'child_config': 'inherit'},
    'old_release_leak_without_subgraphs': {'release': '1.2.18', 'subgraphs': 'no'},
    'fixed_release_without_subgraphs': {'subgraphs': 'no'},
    'own_checkpoint_ns_fixed': {'child_config': 'own_checkpoint_ns'},
    'inherit_namespace_consumer': {'child_config': 'inherit'},
}


def run_preset(name):
    p = dict(BASE)
    p.update(PRESETS[name])
    return run(p)
