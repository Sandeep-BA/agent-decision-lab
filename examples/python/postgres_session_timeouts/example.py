"""Run the timeout model on an agent's stock-update transaction at Belgavi's Book Store. Author: Sandeep Belgavi."""
import json
from pathlib import Path

from timeouts import explain

# An agent tool opens a transaction, reads stock, waits on the model for 4 s, then writes.
AGENT_TX = [('stmt', 20), ('idle', 4000), ('stmt', 30)]
# The same work done right: ask the model first, then a short transaction.
SHORT_TX = [('stmt', 20), ('stmt', 30)]
# A report query that runs for 3 s in autocommit.
REPORT = [('stmt', 3000)]

CASES = {
    'agent_tx_no_timeouts': (AGENT_TX, {}),
    'agent_tx_statement_timeout_only': (AGENT_TX, {'statement_timeout': 500}),
    'agent_tx_idle_in_transaction_1s': (AGENT_TX, {'statement_timeout': 500, 'idle_in_transaction_session_timeout': 1000}),
    'agent_tx_transaction_timeout_2s': (AGENT_TX, {'statement_timeout': 500, 'transaction_timeout': 2000}),
    'short_tx_all_three': (SHORT_TX, {'statement_timeout': 500, 'idle_in_transaction_session_timeout': 1000, 'transaction_timeout': 2000}),
    'report_statement_timeout_2s_transaction_timeout_1s': (REPORT, {'statement_timeout': 2000, 'transaction_timeout': 1000, 'explicit_transaction': False}),
    'report_statement_timeout_only': (REPORT, {'statement_timeout': 2000, 'explicit_transaction': False}),
}


def main():
    recorded = json.loads((Path(__file__).parent / 'recorded_pg18.4.json').read_text(encoding='utf-8'))
    model = {name: explain(seg, **s) for name, (seg, s) in CASES.items()}
    seen = {k: (v.get('error'), v.get('sqlstate'), v.get('closed')) for k, v in recorded.items() if isinstance(v, dict) and 'closed' in v}
    return {'model': model, 'recorded_pg18_4': {k: list(v) for k, v in seen.items()},
            'recorded_role_default': recorded['8_role_default_can_be_raised_by_the_session']}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
