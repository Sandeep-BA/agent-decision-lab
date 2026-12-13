"""A tiny replay engine to show why durable workflow code needs version markers.

Author: Sandeep Belgavi. Teaching code with the same contract as durable execution engines such as
Temporal: workflow code yields commands, the engine records results in a history, and on replay each
command must match the next recorded event. It is not Temporal and has no persistence or workers.
"""
import json
import sys


class NondeterminismError(Exception):
    pass


class Waiting(Exception):
    """The run is blocked on a signal that has not arrived."""


class Ctx:
    def __init__(self, history, activities, signals, prompt_version='prompt-v7'):
        self.history, self.pos, self.commands = list(history), 0, 0
        self.activities, self.signals = activities, dict(signals)
        self.recorded = []
        self.prompt_version = self._marker('prompt_version', prompt_version)

    @property
    def replaying(self):
        return self.pos < len(self.history)

    def _marker(self, name, value):
        if self.replaying and self.history[self.pos][0] == 'marker' and self.history[self.pos][1] == name:
            value = self.history[self.pos][2]
            self.pos += 1
        else:
            self.history.append(('marker', name, value)); self.pos += 1
        return value

    def patched(self, patch_id):
        """True for code reached for the first time; False when replaying a history that passed this point without the marker."""
        if self.replaying:
            ev = self.history[self.pos]
            if ev[0] == 'marker' and ev[1] == 'patch' and ev[2] == patch_id:
                self.pos += 1
                return True
            return False
        self.history.append(('marker', 'patch', patch_id)); self.pos += 1
        return True

    def command(self, kind, name, arg):
        self.commands += 1
        if self.replaying:
            ev = self.history[self.pos]
            if (ev[0], ev[1]) != (kind, name):
                raise NondeterminismError(f'command {self.commands}: code issued {kind} {name}, history has {ev[0]} {ev[1]}')
            self.pos += 1
            return ev[2]
        if kind == 'activity':
            result = self.activities[name](arg, self.prompt_version)
        else:
            if name not in self.signals:
                raise Waiting(name)
            result = self.signals.pop(name)
        self.history.append((kind, name, result)); self.pos += 1
        self.recorded.append(name)
        return result


def run(workflow, history=(), signals=None, case_id='CASE-4410'):
    """Replay the history, then continue live until the workflow ends or waits. Returns (status, history, new_commands)."""
    ctx = Ctx(history, ACTIVITIES, signals or {})
    gen = workflow(ctx, case_id)
    value = None
    try:
        while True:
            kind, name, arg = gen.send(value)
            value = ctx.command(kind, name, arg)
    except StopIteration:
        return 'completed', ctx.history, ctx.recorded
    except Waiting as w:
        return f'waiting for {w}', ctx.history, ctx.recorded


ACTIVITIES = {
    'lookup_order': lambda case, pv: {'case': case, 'order': 'BO-2207', 'amount': 1200},
    'draft_decision': lambda order, pv: {'decision': 'refund', 'amount': order['amount'], 'prompt': pv},
    'fraud_check': lambda order, pv: {'risk': 'low'},
    'issue_refund': lambda draft, pv: {'refunded': draft['amount']},
}


def refund_v1(ctx, case_id):
    order = yield ('activity', 'lookup_order', case_id)
    draft = yield ('activity', 'draft_decision', order)
    yield ('signal', 'approval', None)
    yield ('activity', 'issue_refund', draft)


def refund_v2_unguarded(ctx, case_id):
    order = yield ('activity', 'lookup_order', case_id)
    yield ('activity', 'fraud_check', order)
    draft = yield ('activity', 'draft_decision', order)
    yield ('signal', 'approval', None)
    yield ('activity', 'issue_refund', draft)


def refund_v2(ctx, case_id):
    order = yield ('activity', 'lookup_order', case_id)
    if ctx.patched('fraud-check'):
        yield ('activity', 'fraud_check', order)
    draft = yield ('activity', 'draft_decision', order)
    yield ('signal', 'approval', None)
    yield ('activity', 'issue_refund', draft)


def refund_v3_marker_removed(ctx, case_id):
    """The marker deleted too early: every run takes the new path."""
    yield from refund_v2_unguarded(ctx, case_id)


def stored_histories():
    """Four histories captured from runs, as a replay test suite would keep them."""
    _, v1_waiting, _ = run(refund_v1)
    _, v1_done, _ = run(refund_v1, signals={'approval': 'Geetha'})
    _, v2_waiting, _ = run(refund_v2)
    _, v2_done, _ = run(refund_v2, signals={'approval': 'Geetha'})
    return {'v1_waiting': v1_waiting, 'v1_done': v1_done, 'v2_waiting': v2_waiting, 'v2_done': v2_done}


def replay_all(workflow, histories):
    """Replay every stored history with the given code; report the first nondeterminism error per history."""
    report = {}
    for name, history in histories.items():
        try:
            status, _, new = run(workflow, history)
            report[name] = {'ok': True, 'status': status, 'new_commands': new}
        except NondeterminismError as e:
            report[name] = {'ok': False, 'error': str(e)}
    return report


def main():
    h = stored_histories()
    out = {name: replay_all(wf, h) for name, wf in [('v1', refund_v1), ('v2_unguarded', refund_v2_unguarded),
                                                      ('v2_marked', refund_v2), ('v3_marker_removed', refund_v3_marker_removed)]}
    out['resume_v1_waiting_on_v2_marked'] = run(refund_v2, h['v1_waiting'], {'approval': 'Geetha'})[2]
    out['resume_v2_waiting_on_v2_marked'] = run(refund_v2, h['v2_waiting'], {'approval': 'Geetha'})[2]
    out['prompt_version_recorded'] = h['v1_waiting'][0]
    json.dump(out, sys.stdout, indent=2)
    print()
    return out


if __name__ == '__main__':
    main()
