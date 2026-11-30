"""Offline tests: the rule model reproduces the recorded langgraph 1.2.19 and 1.2.20 runs. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import model, example

HERE = Path(__file__).parent
REC = {v: json.loads((HERE / f'recorded_{v}.json').read_text(encoding='utf-8')) for v in ('1.2.19', '1.2.20')}


def last(version, strict, graph, client):
    return model.run(version, strict, graph, client)['rows'][-1]['outcome']


class T(unittest.TestCase):
    def test_retry_matches_recording(self):
        for v in ('1.2.19', '1.2.20'):
            for mode, strict in (('lenient', 'off'), ('strict', 'on')):
                rec = REC[v][mode]['retry_first_answer']
                out = last(v, strict, 'sequential', model.RETRY)
                if rec['after_retry']['ok']:
                    self.assertEqual(rec['after_retry']['log'], ['refund=yes', 'email=yes'])
                    self.assertEqual(out, 'applied')
                else:
                    self.assertEqual(out, 'refused: ' + rec['after_retry']['reason'])

    def test_ids_shared_only_in_1_2_19(self):
        self.assertTrue(REC['1.2.19']['lenient']['retry_first_answer']['ids_equal'])
        self.assertFalse(REC['1.2.20']['lenient']['retry_first_answer']['ids_equal'])
        self.assertEqual(model.iid('1.2.19', 'sequential', 0), model.iid('1.2.19', 'sequential', 1))
        self.assertNotEqual(model.iid('1.2.20', 'sequential', 0), model.iid('1.2.20', 'sequential', 1))

    def test_other_cases_match_recording(self):
        for v in ('1.2.19', '1.2.20'):
            for mode, strict in (('lenient', 'off'), ('strict', 'on')):
                r = REC[v][mode]
                for key, graph, client in (('empty_map', 'sequential', 'start\nresume {}'), ('bare_value_two_pending', 'parallel', 'start\nresume yes'),
                                           ('unknown_id', 'sequential', 'start\nresume other=yes')):
                    out = last(v, strict, graph, client)
                    if r[key]['ok']:
                        self.assertTrue(out.startswith('ignored'), (v, mode, key, out))
                    elif r[key]['error'] == 'RuntimeError':
                        self.assertTrue(out.startswith('RuntimeError'), (v, mode, key, out))
                    else:
                        self.assertEqual(out, 'refused: ' + r[key]['reason'], (v, mode, key))

    def test_misapplied_counted(self):
        self.assertEqual(model.preset('retry120')['metrics']['misapplied'], 1)
        self.assertEqual(model.preset('retrystrict')['metrics']['answers'], 'q1=yes, q2=no')

    def test_rejects_bad_input(self):
        for bad in ['', 'resume q1=yes', 'start\nresume q2=yes', 'start\nresume a=1 b', 'go']:
            with self.assertRaises(ValueError):
                model.run('1.2.20', 'on', 'sequential', bad)

    def test_expected_json(self):
        self.assertEqual(example.summary(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
