"""Expected-outcome tests for the caller-scoped cache. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import unittest
import scoped_cache as c

REQ = {'model': 'help-desk', 'messages': [{'role': 'user', 'content': 'Summarise the return policy'}]}
G = {'key': 'key-id-geetha', 'user': 'geetha', 'team': 'returns'}
J = {'key': 'key-id-jenya', 'user': 'jenya', 'team': 'returns'}
D = {'key': 'key-id-dinky', 'user': 'dinky', 'team': 'billing'}


class Keys(unittest.TestCase):
    def test_same_caller_same_key(self):
        self.assertEqual(c.cache_key(REQ, G), c.cache_key(dict(REQ), dict(G)))

    def test_different_callers_differ(self):
        self.assertNotEqual(c.cache_key(REQ, G), c.cache_key(REQ, J))

    def test_team_scope_shares_within_team_only(self):
        self.assertEqual(c.cache_key(REQ, G, 'team'), c.cache_key(REQ, J, 'team'))
        self.assertNotEqual(c.cache_key(REQ, G, 'team'), c.cache_key(REQ, D, 'team'))

    def test_unknown_caller_is_not_cached(self):
        self.assertIsNone(c.cache_key(REQ, {'team': 'returns'}))
        cache = c.Cache()
        cache.get_or_call(REQ, {'team': 'returns'}, lambda r, k: 'x')
        self.assertEqual(cache.store, {})
        self.assertEqual(cache.log, [('bypass', None)])

    def test_caller_chosen_key_cannot_cross_partitions(self):
        stolen = c.cache_key({'cache_key': 'shared'}, G)
        self.assertNotEqual(c.cache_key({'cache_key': stolen}, J), stolen)
        self.assertEqual(c.cache_key({'cache_key': stolen}, G), stolen)

    def test_bad_scope(self):
        with self.assertRaises(ValueError):
            c.partition(G, 'org')


class Demo(unittest.TestCase):
    def test_unpartitioned_leaks(self):
        r = c.demo(False)
        self.assertEqual(r['jenya'], r['geetha'])
        self.assertIn('CASE-4101', r['jenya'])
        self.assertEqual([x[0] for x in r['log']], ['miss', 'hit'])

    def test_partitioned_isolates(self):
        r = c.demo(True)
        self.assertIn('CASE-4112', r['jenya'])
        self.assertNotIn('CASE-4101', r['jenya'])
        self.assertEqual([x[0] for x in r['log']], ['miss', 'miss'])


if __name__ == '__main__':
    unittest.main()
