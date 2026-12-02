"""Run the six synthetic agent proposals through design A (publish events) and design B (send commands). Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json
from pathlib import Path

import refunds

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / 'fixtures' / name).read_text(encoding='utf-8'))


def main():
    orders = [dict(o, refunded=refunds.Decimal(o['refunded'])) for o in load('orders.json')]
    proposals = load('agent_proposals.json')
    fresh = lambda: [dict(o) for o in orders]
    return {
        'design_a_agent_publishes_events': refunds.design_a(fresh(), proposals),
        'design_a_with_topic_acl': refunds.design_a(fresh(), proposals, enforce_acl=True),
        'design_b_agent_sends_commands': refunds.design_b(fresh(), proposals),
    }


if __name__ == '__main__':
    print(json.dumps(main(), indent=2, default=str))
