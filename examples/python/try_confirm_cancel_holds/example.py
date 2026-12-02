"""Five order scenarios at Belgavi's Book Store, run against naive and robust TCC participants. Author: Sandeep Belgavi.

Stock starts at 3 copies of one title and the payment account at 100.00 (whole units here).
Holds last 60 seconds. Times are seconds on one logical clock.
"""
import json

from tcc import run

SCENARIOS = {
    'happy_path': [
        (0, 'stock', 'try', 'TX-1', 1), (0, 'payment', 'try', 'TX-1', 30),
        (2, 'stock', 'confirm', 'TX-1', 0), (2, 'payment', 'confirm', 'TX-1', 0)],
    'payment_refused_then_cancel': [
        (0, 'stock', 'try', 'TX-2', 1), (0, 'payment', 'try', 'TX-2', 500),
        (1, 'stock', 'cancel', 'TX-2', 0), (1, 'payment', 'cancel', 'TX-2', 0)],
    # The stock try is delayed in the network; the coordinator times out and cancels first.
    'cancel_arrives_before_try': [
        (0, 'payment', 'try', 'TX-3', 30), (6, 'stock', 'cancel', 'TX-3', 0),
        (6, 'payment', 'cancel', 'TX-3', 0), (8, 'stock', 'try', 'TX-3', 1)],
    # The first stock try succeeded but its reply was lost; the agent's tool call retries it.
    'retried_try': [
        (0, 'stock', 'try', 'TX-4', 1), (5, 'stock', 'try', 'TX-4', 1), (5, 'payment', 'try', 'TX-4', 30),
        (7, 'stock', 'confirm', 'TX-4', 0), (7, 'payment', 'confirm', 'TX-4', 0)],
    # Jenya's order waits on a review for 90 s; the hold lapses and Geetha's order buys the last copies.
    'confirm_after_hold_expired': [
        (0, 'stock', 'try', 'TX-5', 1), (0, 'payment', 'try', 'TX-5', 30),
        (70, 'stock', 'try', 'TX-6', 3), (70, 'payment', 'try', 'TX-6', 60),
        (71, 'stock', 'confirm', 'TX-6', 0), (71, 'payment', 'confirm', 'TX-6', 0),
        (90, 'stock', 'confirm', 'TX-5', 0), (90, 'payment', 'confirm', 'TX-5', 0)],
}


def main():
    out = {}
    for name, script in SCENARIOS.items():
        out[name] = {}
        for label, robust in (('naive', False), ('robust', True)):
            r = run(script, robust)
            out[name][label] = {k: r[k] for k in ('stock_available', 'funds_available', 'oversold',
                                                  'holds_open_after_coordinator_finished', 'confirmed')}
            if robust:
                out[name]['robust_log'] = r['log']
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
