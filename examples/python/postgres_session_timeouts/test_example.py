"""Expected outcomes for this example. Author: Sandeep Belgavi."""
import json
import os
import unittest
from pathlib import Path

import example
from timeouts import first_to_fire

HERE = Path(__file__).parent


class SessionTimeouts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = example.main()
        cls.rec = json.loads((HERE / 'recorded_pg18.4.json').read_text(encoding='utf-8'))

    def test_matches_recorded_output(self):
        with open(HERE / 'expected.json', encoding='utf-8') as f:
            self.assertEqual(json.loads(json.dumps(self.r)), json.load(f))

    def test_statement_timeout_does_not_stop_an_idle_transaction(self):
        self.assertIsNone(self.r['model']['agent_tx_statement_timeout_only']['fires'])

    def test_idle_and_transaction_timeouts_end_the_session(self):
        m = self.r['model']
        self.assertEqual((m['agent_tx_idle_in_transaction_1s']['fires'], m['agent_tx_idle_in_transaction_1s']['ends']),
                         ('idle_in_transaction_session_timeout', 'session'))
        self.assertEqual(m['agent_tx_transaction_timeout_2s']['at_ms'], 2000)

    def test_shorter_transaction_timeout_wins_over_statement_timeout(self):
        self.assertEqual(self.r['model']['report_statement_timeout_2s_transaction_timeout_1s']['fires'], 'transaction_timeout')

    def test_model_agrees_with_the_recording(self):
        rec = self.rec
        self.assertEqual((rec['1_statement_timeout_autocommit']['sqlstate'], rec['1_statement_timeout_autocommit']['closed']), ('57014', False))
        self.assertEqual(rec['2_statement_timeout_in_transaction']['next_statement']['sqlstate'], '25P02')
        self.assertEqual((rec['3_idle_in_transaction_session_timeout']['closed'], rec['3_idle_in_transaction_session_timeout']['qty_after']), (True, 15))
        self.assertEqual(rec['4_transaction_timeout_many_short_statements']['statements_completed'], 3)
        self.assertEqual(first_to_fire([('stmt', 300)] * 4, transaction_timeout=1000)[2], 3)
        for k in ('4_transaction_timeout_many_short_statements', '5_transaction_timeout_one_autocommit_statement', '6_both_set_shorter_fires'):
            self.assertEqual((rec[k]['sqlstate'], rec[k]['closed']), ('25P04', True))
        self.assertEqual(rec['8_role_default_can_be_raised_by_the_session'], {'new_session_sees': '1500ms', 'after_session_set': '10min'})

    @unittest.skipUnless(os.environ.get('PG_BIN'), 'set PG_BIN to PostgreSQL 17+ binaries to re-run the live probe')
    def test_live_probe(self):
        import live_probe
        live = live_probe.main()
        for k in ('1_statement_timeout_autocommit', '4_transaction_timeout_many_short_statements', '7_idle_session_timeout'):
            self.assertEqual(live[k]['closed'], self.rec[k]['closed'])


if __name__ == '__main__':
    unittest.main()
