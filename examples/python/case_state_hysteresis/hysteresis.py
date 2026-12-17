"""Case state guards for an agent that reclassifies cases. Author: Sandeep Belgavi.

An agent scores a help-desk case every tick (for example every 5 minutes) with a confidence that the case
is urgent. A naive loop sets the state straight from the score and flips on every wobble around the
threshold. The deterministic state machine below adds four guards: separate enter and exit thresholds
(hysteresis), consecutive confirmations, a minimum dwell time and a transition budget that freezes the
case for a person once spent. Synthetic scores only; no model is called.
"""
import argparse, json

MOD = 2147483647  # Park-Miller minimal standard generator, identical in the JavaScript lab


def scores(seed=17, ticks=96, before=0.68, after=0.86, change_at=48, noise=0.13):
    """Deterministic synthetic scores: a level that steps up at change_at, plus bounded noise."""
    x = seed % MOD or 1
    out = []
    for t in range(ticks):
        x = (x * 48271) % MOD
        jitter = (x / MOD) * 2 - 1
        base = before if t < change_at else after
        out.append(round(min(1.0, max(0.0, base + noise * jitter)), 4))
    return out


def run(series, enter=0.75, exit=0.75, confirm=1, dwell=0, budget=0, change_at=48, tick_minutes=5):
    """Replay a score series through the guards. budget 0 means unlimited; dwell is in ticks."""
    if not 0 <= exit <= enter <= 1:
        raise ValueError('need 0 <= exit <= enter <= 1')
    if confirm < 1 or dwell < 0 or budget < 0:
        raise ValueError('confirm >= 1, dwell >= 0, budget >= 0')
    state, since, streak, transitions, frozen = 'normal', 0, 0, 0, None
    trace, first_true_entry, false_entries = [], None, 0
    for t, s in enumerate(series):
        want = 'urgent' if (s >= enter if state == 'normal' else s >= exit) else 'normal'
        if frozen is not None:
            trace.append((t, s, state, 'frozen: waiting for a person'))
            continue
        streak = streak + 1 if want != state else 0
        held = t - since < dwell
        if want != state and streak >= confirm and not held:
            if budget and transitions >= budget:
                frozen = t
                trace.append((t, s, state, f'budget of {budget} transitions spent: freeze and escalate'))
                continue
            state, since, streak = want, t, 0
            transitions += 1
            if state == 'urgent':
                if t >= change_at and first_true_entry is None:
                    first_true_entry = t
                if t < change_at:
                    false_entries += 1
            trace.append((t, s, state, 'transition'))
        else:
            why = 'held by dwell' if (want != state and held) else ('waiting for confirmations' if want != state else 'no change')
            trace.append((t, s, state, why))
    urgent_before = sum(1 for t, _, st, _ in trace if t < change_at and st == 'urgent')
    delay = None if first_true_entry is None else (first_true_entry - change_at) * tick_minutes
    return {'transitions': transitions, 'notifications': transitions, 'false_entries': false_entries,
            'urgent_ticks_before_change': urgent_before, 'detection_delay_minutes': delay,
            'frozen_at_tick': frozen, 'final_state': state, 'trace': trace}


PRESETS = {
    'naive': dict(enter=0.75, exit=0.75, confirm=1, dwell=0, budget=0),
    'hysteresis': dict(enter=0.80, exit=0.66, confirm=1, dwell=0, budget=0),
    'confirmed': dict(enter=0.80, exit=0.66, confirm=2, dwell=0, budget=0),
    'dwell_only': dict(enter=0.75, exit=0.75, confirm=1, dwell=6, budget=0),
    'budget_only': dict(enter=0.75, exit=0.75, confirm=1, dwell=0, budget=4),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    series = scores()
    rows = {}
    for name, cfg in PRESETS.items():
        r = run(series, **cfg)
        r.pop('trace')
        rows[name] = r
    if a.json:
        print(json.dumps(rows, indent=1))
        return
    for name, r in rows.items():
        print(f"{name:12} transitions={r['transitions']:2} false_entries={r['false_entries']:2} "
              f"urgent_ticks_before_change={r['urgent_ticks_before_change']:2} delay_min={r['detection_delay_minutes']} frozen={r['frozen_at_tick']}")


if __name__ == '__main__':
    main()
