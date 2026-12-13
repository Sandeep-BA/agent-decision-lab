"""Deterministic simulation test of an agent refund step: seeded scheduler, fake clock, scripted model.

Author: Sandeep Belgavi. Original teaching code. One seed fixes every choice the simulation makes:
when each case starts, how long each model call takes, and which of two events due at the same
simulated second runs first. A failing seed therefore reproduces the same interleaving every time.
"""
import heapq
import json
import random
import sys

TIMEOUT = 30          # seconds the step waits for the model before retrying
CASES = ['CASE-6101', 'CASE-6102', 'CASE-6103']


class Sim:
    def __init__(self, seed, fixed):
        self.rng = random.Random(seed)
        self.now = 0
        self.queue = []                 # (time, order, callback)
        self.order = 0
        self.fixed = fixed
        self.ledger = []                # (case, attempt) refunds issued
        self.keys = set()               # idempotency keys seen by the payment tool
        self.trace = []

    def at(self, delay, fn):
        self.order += 1
        # Ties are broken by a seeded random draw, not by insertion order: the scheduler explores orderings.
        heapq.heappush(self.queue, (self.now + delay, self.rng.random(), self.order, fn))

    def run(self):
        while self.queue:
            self.now, _, _, fn = heapq.heappop(self.queue)
            fn()
        return self

    # --- the system under test -------------------------------------------------
    def model_call(self, case, attempt, on_result):
        # Scripted latencies: mostly fast; 30 s ties with the timeout and 45 s misses it.
        latency = self.rng.choices([5, 12, 28, 30, 45], weights=[45, 30, 20, 4, 1])[0]
        self.trace.append((self.now, case, f'model call attempt {attempt}, answers in {latency}s'))
        self.at(latency, lambda: on_result(case, attempt, {'decision': 'refund', 'amount': 1200}))

    def issue_refund(self, case, attempt):
        key = f'refund:{case}'
        if self.fixed and key in self.keys:
            self.trace.append((self.now, case, f'attempt {attempt}: duplicate key {key}, no second refund'))
            return
        self.keys.add(key)
        self.ledger.append((case, attempt))
        self.trace.append((self.now, case, f'attempt {attempt}: refund issued'))

    def start(self, case):
        state = {'current': 1, 'done': False}

        def on_result(case, attempt, answer):
            if self.fixed and (attempt != state['current'] or state['done']):
                self.trace.append((self.now, case, f'late answer from attempt {attempt} discarded'))
                return
            state['done'] = True
            self.issue_refund(case, attempt)

        def on_timeout(attempt):
            if state['done'] or attempt != state['current']:
                return
            self.trace.append((self.now, case, f'attempt {attempt} timed out, retrying'))
            state['current'] = attempt + 1
            self.model_call(case, attempt + 1, on_result)
            self.at(TIMEOUT, lambda: on_timeout(attempt + 1))

        self.model_call(case, 1, on_result)
        self.at(TIMEOUT, lambda: on_timeout(1))


def simulate(seed, fixed=False):
    sim = Sim(seed, fixed)
    for i, case in enumerate(CASES):
        sim.at(sim.rng.choice([0, 1, 2]), (lambda c: lambda: sim.start(c))(case))
    sim.run()
    per_case = {c: sum(1 for x, _ in sim.ledger if x == c) for c in CASES}
    return {'seed': seed, 'refunds_per_case': per_case, 'violations': [c for c, n in per_case.items() if n != 1],
            'trace': [f't={t:>3}s {c} {msg}' for t, c, msg in sim.trace]}


def survey(seeds=1000, fixed=False):
    failing = [s for s in range(seeds) if simulate(s, fixed)['violations']]
    return {'seeds': seeds, 'failing_seeds': len(failing), 'first_failing_seed': failing[0] if failing else None}


def main():
    before, after = survey(), survey(fixed=True)
    seed = before['first_failing_seed']
    out = {'unfixed': before, 'fixed': after, 'replay_of_first_failing_seed': simulate(seed),
           'same_seed_after_fix': simulate(seed, fixed=True)}
    json.dump(out, sys.stdout, indent=2)
    print()
    return out


if __name__ == '__main__':
    main()
