"""Tests for the stream routing model. Author: Sandeep Belgavi. Standard library only."""
import json
import unittest
from pathlib import Path

import model

HERE = Path(__file__).resolve().parent
LABEL = {'1.2.18': '1.2.18', '1.2.19': '1.2.19-1.2.21', '1.2.20': '1.2.19-1.2.21', '1.2.21': '1.2.19-1.2.21', '1.2.22': '1.2.22'}


def run(**over):
    p = dict(model.BASE)
    p.update(over)
    return model.run(p)


class DeliveryTableMatchesRecordings(unittest.TestCase):
    def test_every_recorded_case(self):
        for v, label in LABEL.items():
            rec = json.loads((HERE / 'recorded' / f'langgraph-{v}.json').read_text(encoding='utf-8'))
            self.assertEqual(rec['langgraph'], v)
            for case in rec['cases']:
                sub = case['subgraphs']
                delivered, ns = model.delivery(label, case['child_config'], sub)
                self.assertEqual(case['token_chunks'], 7 if delivered else 0, (v, case['child_config'], sub))
                if delivered:
                    want = json.dumps(list(ns)) if ns is not None else 'null'
                    if ns and ns[0] == 'delegate:<task-id>':
                        want = json.dumps(['delegate:<task-id>'])
                    self.assertEqual(case['token_namespaces'], [want], (v, case['child_config'], sub))
                self.assertEqual(case['parent_token_chunks'], 5)
                self.assertEqual(case['parent_token_namespaces'], ['[]' if sub else 'null'])
                whole = [e for e in case['non_chunk_events'] if e[0] == 'delegate']
                self.assertEqual(len(whole), 0 if delivered else 1, (v, case['child_config'], sub))


class Outcomes(unittest.TestCase):
    def test_fixed_release_misfiles_child_tokens_by_namespace(self):
        m = run()['metrics']
        self.assertEqual((m['child_chunks_delivered'], m['child_chunks_in_parent_bubble'], m['stream_contract_check']), (7, 7, 'fail'))
        self.assertEqual(m['child_namespace'], '()')

    def test_node_metadata_consumer_files_correctly(self):
        m = run(consumer='node_metadata')['metrics']
        self.assertEqual((m['child_chunks_in_child_panel'], m['parent_chunks_misfiled'], m['stream_contract_check']), (7, 0, 'pass'))

    def test_regression_drops_child_tokens_but_final_result_passes(self):
        r = run(release='1.2.19-1.2.21')
        self.assertEqual(r['metrics']['child_chunks_delivered'], 0)
        self.assertEqual(r['metrics']['child_whole_messages'], 1)
        self.assertEqual(r['metrics']['final_result_check'], 'pass')
        self.assertEqual(r['metrics']['stream_contract_check'], 'fail')

    def test_inherit_is_unaffected_by_release(self):
        for rel in model.RELEASES:
            m = run(release=rel, child_config='inherit', consumer='node_metadata')['metrics']
            self.assertEqual((m['child_chunks_delivered'], m['stream_contract_check']), (7, 'pass'))

    def test_old_release_leaks_without_subgraphs(self):
        m = run(release='1.2.18', subgraphs='no')['metrics']
        self.assertTrue(m['leaked_into_caller_stream'])
        self.assertEqual(m['stream_contract_check'], 'fail')
        self.assertFalse(run(subgraphs='no')['metrics']['leaked_into_caller_stream'])

    def test_rejects_bad_inputs(self):
        for over in ({'child_tokens': 41}, {'parent_tokens': -1}, {'release': '1.3.0'}, {'child_config': 'shared'}, {'subgraphs': True}, {'consumer': 'guess'}, {'child_tokens': 2.5}):
            with self.assertRaises(ValueError):
                run(**over)

    def test_example_output_is_pinned(self):
        import example
        self.assertEqual(example.build(), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))


if __name__ == '__main__':
    unittest.main()
