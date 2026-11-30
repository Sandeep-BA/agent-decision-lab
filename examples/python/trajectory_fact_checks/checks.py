"""Step-boundary fact checks and harness termination rules for recorded agent runs.

Author: Sandeep Belgavi. Original teaching example; synthetic trajectories only.

A run is a list of steps. A step can be an agent message that states facts (with an optional
source), an observation from a tool, or a harness event. The checks:
  unsourced_fact    a stated fact with no source is refused before it is stored
  contradicted      a stated fact disagrees with the system of record (the order store)
  ignored_evidence  an observation contradicts a fact the run already holds, and a later
                    step still uses the old value
  final_answer      the final answer must be produced by an agent step; a harness-produced
                    answer after a crash makes the run "harness_terminated", not an agent failure
"""

RECORDS = {'CASE-6201': {'order': 'ORD-8101', 'total': 1180, 'delivered': '2026-10-30'},
           'CASE-6202': {'order': 'ORD-8102', 'total': 460, 'delivered': '2026-11-02'}}


def check_run(run):
    case = RECORDS[run['case']]
    beliefs, evidence, findings = {}, {}, []
    final = None
    for i, step in enumerate(run['steps'], 1):
        kind = step['kind']
        if kind == 'agent':
            for key, value in step.get('facts', {}).items():
                src = step.get('sources', {}).get(key)
                if src is None:
                    findings.append({'step': i, 'check': 'unsourced_fact', 'detail': '%s=%s stated without a source' % (key, value)})
                    continue
                if key in case and case[key] != value:
                    findings.append({'step': i, 'check': 'contradicted', 'detail': '%s=%s but the record says %s' % (key, value, case[key])})
                beliefs[key] = (value, i)
            for key in step.get('uses', []):
                if key in beliefs and key in evidence and beliefs[key][0] != evidence[key][0]:
                    findings.append({'step': i, 'check': 'ignored_evidence',
                                     'detail': 'uses %s=%s from step %d after step %d observed %s' % (key, beliefs[key][0], beliefs[key][1], evidence[key][1], evidence[key][0])})
            if 'final_answer' in step:
                final = ('agent', step['final_answer'])
        elif kind == 'observation':
            for key, value in step.get('facts', {}).items():
                evidence[key] = (value, i)
                if key in beliefs and beliefs[key][0] != value:
                    findings.append({'step': i, 'check': 'evidence_against', 'detail': 'observation says %s=%s, the run holds %s' % (key, value, beliefs[key][0])})
        elif kind == 'harness':
            if 'final_answer' in step:
                final = ('harness', step['final_answer'])
    if final is None:
        outcome = 'no_answer'
    elif final[0] == 'harness':
        outcome = 'harness_terminated'
    elif any(f['check'] in ('contradicted', 'ignored_evidence', 'unsourced_fact') for f in findings):
        outcome = 'agent_error_detectable'
    else:
        outcome = 'agent_answer'
    return {'run': run['id'], 'outcome': outcome, 'findings': findings}


RUNS = [
    {'id': 'run-1', 'case': 'CASE-6201', 'steps': [
        {'kind': 'agent', 'facts': {'order': 'ORD-8101'}, 'sources': {'order': 'case form'}},
        {'kind': 'observation', 'facts': {'total': 1180}},
        {'kind': 'agent', 'facts': {'total': 1180}, 'sources': {'total': 'orders.get ORD-8101'}},
        {'kind': 'agent', 'uses': ['total'], 'final_answer': 'Refund 1180 for ORD-8101'}]},
    {'id': 'run-2', 'case': 'CASE-6201', 'steps': [
        {'kind': 'agent', 'facts': {'total': 1810}, 'sources': {'total': 'customer email'}},
        {'kind': 'observation', 'facts': {'total': 1180}},
        {'kind': 'agent', 'facts': {}, 'uses': ['total']},
        {'kind': 'agent', 'uses': ['total'], 'final_answer': 'Refund 1810 for ORD-8101'}]},
    {'id': 'run-3', 'case': 'CASE-6202', 'steps': [
        {'kind': 'agent', 'facts': {'delivered': '2026-10-02'}},
        {'kind': 'agent', 'final_answer': 'Return window closed'}]},
    {'id': 'run-4', 'case': 'CASE-6202', 'steps': [
        {'kind': 'agent', 'facts': {'order': 'ORD-8102'}, 'sources': {'order': 'case form'}},
        {'kind': 'harness', 'event': 'provider returned HTTP 400 (content filter) on the planner call'},
        {'kind': 'harness', 'final_answer': 'Refund approved'}]},
    {'id': 'run-5', 'case': 'CASE-6202', 'steps': [
        {'kind': 'agent', 'facts': {'order': 'ORD-8102'}, 'sources': {'order': 'case form'}},
        {'kind': 'harness', 'event': 'step budget exhausted'}]},
]


def summarize(results):
    counts = {}
    for r in results:
        counts[r['outcome']] = counts.get(r['outcome'], 0) + 1
    agent_runs = sum(v for k, v in counts.items() if k != 'harness_terminated')
    return {'runs': len(results), 'by_outcome': dict(sorted(counts.items())),
            'agent_attributable_runs': agent_runs, 'harness_terminated_runs': counts.get('harness_terminated', 0)}
