"""Expected-outcome tests against langgraph-checkpoint 4.4.1. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest
import importlib.metadata as md
import scan_rows as s


class Scan(unittest.TestCase):
    def test_pinned_version(self):
        self.assertEqual(md.version('langgraph-checkpoint'), '4.4.1')

    def test_messages_load_without_allowlist(self):
        r = {x['thread']: x for x in s.scan(s.ROWS)}
        self.assertEqual(r['CASE-6001']['revived_as'], 'HumanMessage')
        self.assertFalse(r['CASE-6001']['raw_envelope'])

    def test_unlisted_classes_stay_raw_and_name_the_entry(self):
        r = {x['thread']: x for x in s.scan(s.ROWS)}
        self.assertTrue(r['CASE-6002']['raw_envelope'])
        self.assertEqual(r['CASE-6002']['needs'], [['langchain_core', 'agents', 'AgentAction']])
        self.assertTrue(r['CASE-6003']['raw_envelope'])
        self.assertEqual(r['CASE-6004']['result'], 'not a json row')

    def test_exact_import_path_unblocks_one_class(self):
        r = {x['thread']: x for x in s.scan(s.ROWS, [('langchain_core', 'agents', 'AgentAction')])}
        self.assertEqual(r['CASE-6002']['revived_as'], 'AgentAction')
        self.assertTrue(r['CASE-6003']['raw_envelope'])

    def test_legacy_id_as_entry_does_not_match(self):
        r = {x['thread']: x for x in s.scan(s.ROWS, [('langchain', 'schema', 'agent', 'AgentAction')])}
        self.assertTrue(r['CASE-6002']['raw_envelope'])


if __name__ == '__main__':
    unittest.main()
