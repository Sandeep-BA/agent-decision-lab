"""One durable workflow per case: an offline model of documented workflow-ID rules. Author: Sandeep Belgavi.

This is NOT a Temporal server. It replays synthetic help-desk triggers for Belgavi's Book Store cases against a small
model of the rules Temporal documents for starting a workflow with an ID that is already in use:

- at most one open (running) execution per workflow ID;
- the ID-conflict policy decides what happens when an execution with that ID is running:
  FAIL (the documented default), USE_EXISTING, TERMINATE_EXISTING;
- the ID-reuse policy decides whether a closed ID may start again:
  ALLOW_DUPLICATE (the documented default), ALLOW_DUPLICATE_FAILED_ONLY, REJECT_DUPLICATE;
- signal-with-start signals a running execution, or starts one and signals it.

A run issues its refund three minutes after it starts and completes three minutes later, unless the fixture says
the run fails first. The point is to count, per strategy, duplicate refunds, triggers whose content never reached a
workflow, and errors returned to the caller.
"""
import json
from pathlib import Path

VERSION = '2026-11-19.1'
STRATEGIES = {
    'random_id_per_trigger': {'id': 'random', 'conflict': 'FAIL', 'reuse': 'ALLOW_DUPLICATE', 'signal': False},
    'case_id_default_policies': {'id': 'case', 'conflict': 'FAIL', 'reuse': 'ALLOW_DUPLICATE', 'signal': False},
    'case_id_use_existing': {'id': 'case', 'conflict': 'USE_EXISTING', 'reuse': 'ALLOW_DUPLICATE', 'signal': False},
    'case_id_terminate_existing': {'id': 'case', 'conflict': 'TERMINATE_EXISTING', 'reuse': 'ALLOW_DUPLICATE', 'signal': False},
    'case_id_signal_with_start': {'id': 'case', 'conflict': 'USE_EXISTING', 'reuse': 'ALLOW_DUPLICATE', 'signal': True},
    'case_id_signal_with_start_failed_only': {'id': 'case', 'conflict': 'USE_EXISTING', 'reuse': 'ALLOW_DUPLICATE_FAILED_ONLY', 'signal': True},
}
REFUND_AFTER, COMPLETE_AFTER = 3, 6


def load_fixture():
    return json.loads((Path(__file__).resolve().parent / 'fixtures' / 'triggers.json').read_text(encoding='utf-8'))


class Engine:
    def __init__(self, conflict, reuse):
        self.conflict, self.reuse = conflict, reuse
        self.runs = []          # every execution ever started
        self.log = []

    def open_run(self, wid):
        return next((r for r in self.runs if r['wid'] == wid and r['status'] == 'running'), None)

    def closed_runs(self, wid):
        return [r for r in self.runs if r['wid'] == wid and r['status'] != 'running']

    def advance(self, now):
        for r in self.runs:
            if r['status'] != 'running':
                continue
            if r['fail_at'] is not None and now >= r['fail_at'] and not r['refunded']:
                r['status'] = 'failed'
                self.log.append(f"t={r['fail_at']}: {r['wid']} run {r['run']} failed before its refund step")
                continue
            if not r['refunded'] and now >= r['start'] + REFUND_AFTER:
                r['refunded'] = True
                self.log.append(f"t={r['start'] + REFUND_AFTER}: {r['wid']} run {r['run']} issued a refund for {r['case']}")
            if r['refunded'] and now >= r['start'] + COMPLETE_AFTER:
                r['status'] = 'completed'

    def start(self, wid, case, t, trig, signal):
        """Returns (outcome, run or None). Applies the conflict policy, then the reuse policy."""
        running = self.open_run(wid)
        if running:
            if self.conflict == 'USE_EXISTING':
                if signal:
                    running['signals'].append(trig['id'])
                    return 'signalled the running execution', running
                return 'returned the running execution (trigger content not delivered)', running
            if self.conflict == 'FAIL':
                return 'error: workflow execution already started', None
            running['status'] = 'terminated'
            self.log.append(f"t={t}: {wid} run {running['run']} terminated by a new start")
        closed = self.closed_runs(wid)
        if closed:
            if self.reuse == 'REJECT_DUPLICATE':
                return 'error: ID already used by a closed execution', None
            if self.reuse == 'ALLOW_DUPLICATE_FAILED_ONLY' and any(r['status'] == 'completed' for r in closed):
                return 'error: ID belongs to a completed execution', None
        run = {'wid': wid, 'case': case, 'run': len([r for r in self.runs if r['wid'] == wid]) + 1, 'start': t,
               'status': 'running', 'refunded': False, 'signals': [trig['id']] if signal else [],
               'first_trigger': trig['id'], 'fail_at': t + trig['fails_after'] if trig.get('fails_after') is not None else None}
        self.runs.append(run)
        return 'started a new execution', run


def run(strategy, fixture=None):
    if strategy not in STRATEGIES:
        raise ValueError('unknown strategy ' + strategy)
    cfg = STRATEGIES[strategy]
    triggers = sorted(fixture or load_fixture(), key=lambda x: (x['t'], x['id']))
    eng = Engine(cfg['conflict'], cfg['reuse'])
    delivered, rows = set(), []
    for n, trig in enumerate(triggers):
        eng.advance(trig['t'])
        wid = (f"refund-{trig['case']}" if cfg['id'] == 'case' else f"refund-{trig['case']}-{n + 1:03d}")
        outcome, r = eng.start(wid, trig['case'], trig['t'], trig, cfg['signal'])
        if r is not None and (outcome.startswith('started') or outcome.startswith('signalled')):
            delivered.add(trig['id'])
        rows.append({'t': trig['t'], 'trigger': trig['id'], 'case': trig['case'], 'source': trig['source'],
                     'workflow_id': wid, 'outcome': outcome})
        eng.log.append(f"t={trig['t']}: {trig['id']} ({trig['source']}) for {trig['case']} -> {wid}: {outcome}")
    eng.advance(10 ** 6)
    refunds = {}
    for r in eng.runs:
        if r['refunded']:
            refunds[r['case']] = refunds.get(r['case'], 0) + 1
    meaningful = [t for t in triggers if not t.get('duplicate_delivery')]
    lost = [t['id'] for t in meaningful if t['id'] not in delivered]
    m = {'strategy': strategy, 'executions_started': len(eng.runs),
         'cases_with_duplicate_refunds': sum(1 for c, k in refunds.items() if k > 1),
         'extra_refunds': sum(k - 1 for k in refunds.values() if k > 1),
         'cases_refunded': len(refunds),
         'new_information_not_delivered': len(lost), 'lost_triggers': lost,
         'errors_returned_to_caller': sum(1 for x in rows if x['outcome'].startswith('error')),
         'executions_terminated': sum(1 for r in eng.runs if r['status'] == 'terminated')}
    return {'model_version': VERSION, 'policies': cfg, 'metrics': m, 'rows': rows, 'trace': eng.log}
