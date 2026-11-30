"""Tests for the shared cache rules. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example
from cache import Response, SharedCache, directives


class SharedCacheTests(unittest.TestCase):
    def leaks(self, name):
        return example.run(name)['leaks']

    def test_browser_max_age_leaks_through_a_shared_cache(self):
        self.assertEqual(self.leaks('max_age_for_browsers'), 2)

    def test_private_and_no_store_stop_it(self):
        self.assertEqual((self.leaks('private'), self.leaks('no_store')), (0, 0))

    def test_cdn_minimum_ttl_overrides_private(self):
        self.assertEqual(self.leaks('private_but_cdn_min_ttl_300'), 2)

    def test_authorization_rules(self):
        self.assertEqual(self.leaks('authorization_header'), 0)
        self.assertEqual(self.leaks('authorization_with_public'), 2)

    def test_set_cookie_does_not_inhibit_caching(self):
        r = example.run('set_cookie_on_cacheable_page')
        self.assertEqual([x['set_cookie_for'] for x in r['rows']], ['cart=geetha'] * 4)

    def test_vary_and_cache_key(self):
        self.assertEqual((self.leaks('vary_cookie'), example.run('vary_cookie')['hits']), (0, 1))
        self.assertEqual(self.leaks('cookie_in_cache_key'), 0)

    def test_vary_star_never_matches(self):
        c = SharedCache()
        origin = lambda p, r: Response('geetha', {'Cache-Control': 'max-age=60', 'Vary': '*'})
        c.get('/a', {}, 0, origin)
        self.assertEqual(c.get('/a', {}, 1, origin)[1], 'miss')

    def test_directive_parsing(self):
        self.assertEqual(directives('Private, max-age="60"'), {'private': True, 'max-age': '60'})

    def test_matches_expected(self):
        e = json.loads(Path(__file__).with_name('expected.json').read_text(encoding='utf-8'))
        self.assertEqual(json.loads(json.dumps({n: example.run(n) for n in example.SCENARIOS})), e)


if __name__ == '__main__':
    unittest.main()
