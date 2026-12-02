"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import unittest
from decimal import Decimal

import example
import refunds


class CommandsNotEvents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads(json.dumps(example.main(), default=str))

    def test_matches_recorded_output(self):
        with open('expected.json', encoding='utf-8') as f:
            self.assertEqual(self.r, json.load(f))

    def test_published_events_pay_every_proposal(self):
        a = self.r['design_a_agent_publishes_events']
        self.assertEqual((a['refunds_paid'], a['money_paid'], a['orders_overpaid'], a['overpaid_amount']), (6, '131.49', 5, '95.49'))

    def test_topic_permission_turns_the_mistake_into_an_error(self):
        a = self.r['design_a_with_topic_acl']
        self.assertEqual((a['refunds_paid'], len(a['publishes_blocked_by_acl'])), (0, 6))

    def test_commands_pay_only_the_eligible_refund(self):
        b = self.r['design_b_agent_sends_commands']
        self.assertEqual((b['refunds_paid'], b['money_paid'], b['orders_overpaid']), (1, '24.00', 0))
        statuses = [(x['proposal_id'], x['status'], x['duplicate']) for x in b['replies_to_agent']]
        self.assertEqual(statuses, [('P1', 'issued', False), ('P2', 'rejected', False), ('P3', 'needs_person', False),
                                    ('P4', 'rejected', False), ('P5', 'issued', True), ('P6', 'rejected', False)])

    def test_consumer_guard_drops_events_from_the_wrong_writer(self):
        broker = refunds.Broker(enforce_acl=False)
        broker.publish('help-desk-agent', refunds.EVENTS_TOPIC, {'type': 'RefundIssued', 'order_id': 'BB-3101', 'amount': '1.00', 'case': 'X'})
        paid, dropped = refunds.ledger_payouts(broker, guard=True)
        self.assertEqual((len(paid), len(dropped)), (0, 1))
        self.assertIn('no causation_id', dropped[0][1])

    def test_event_is_emitted_only_after_the_outcome_is_recorded(self):
        broker = refunds.Broker(enforce_acl=True)
        svc = refunds.RefundService([{'order_id': 'BB-1', 'paid': '10.00', 'refunded': Decimal('0'), 'days_since_delivery': 1}], broker)
        svc.handle({'command_id': 'c1', 'case': 'CASE-1', 'order_id': 'BB-1', 'amount': '10.00'})
        self.assertIn('c1', svc.seen_commands)
        self.assertEqual(broker.topics[refunds.EVENTS_TOPIC][0]['causation_id'], 'c1')


if __name__ == '__main__':
    unittest.main()
