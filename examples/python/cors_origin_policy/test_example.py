"""Offline tests for the CORS policy and the lab rule model. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex
import model


class CorsTest(unittest.TestCase):
    def test_listed_origin_gets_exact_echo_and_credentials(self):
        h = ex.cors_headers('https://help.bookstore.example', 'GET')
        self.assertEqual(h['Access-Control-Allow-Origin'], 'https://help.bookstore.example')
        self.assertEqual(h['Access-Control-Allow-Credentials'], 'true')
        self.assertEqual(h['Vary'], 'Origin')

    def test_unlisted_null_and_lookalike_get_no_allow_origin_but_still_vary(self):
        for o in ('https://evil.example', 'null', 'https://evilbookstore.example', 'https://help.bookstore.example.evil.example', None):
            self.assertEqual(ex.cors_headers(o, 'GET'), {'Vary': 'Origin'}, o)

    def test_preflight_checks_method_and_headers(self):
        ok = ex.cors_headers('https://help.bookstore.example', 'PATCH', 'X-Case-Id, Content-Type', True)
        self.assertIn('Access-Control-Allow-Methods', ok)
        self.assertEqual(ex.cors_headers('https://help.bookstore.example', 'DELETE', '', True), {'Vary': 'Origin'})
        self.assertEqual(ex.cors_headers('https://help.bookstore.example', 'PATCH', 'X-Debug', True), {'Vary': 'Origin'})

    def test_lab_model_flags_every_weak_policy(self):
        v = {k: model.preset(k)['metrics']['verdict'] for k in model.PRESETS}
        for k in ('reflect_none', 'reflect_lax', 'suffix', 'regex', 'null_allowed'):
            self.assertEqual(v[k], 'data exposed to untrusted origins', k)
        self.assertEqual(v['exact'], 'safe for these requests')
        self.assertEqual(v['wildcard_creds'], 'safe but breaks trusted pages')

    def test_lab_model_follows_the_fetch_cors_check(self):
        self.assertFalse(model._cors_check(None, True, 'https://a.example', 'include')[0])
        self.assertFalse(model._cors_check('*', True, 'https://a.example', 'include')[0])
        self.assertTrue(model._cors_check('*', False, 'https://a.example', 'omit')[0])
        self.assertFalse(model._cors_check('https://a.example', False, 'https://a.example', 'include')[0])
        self.assertTrue(model._cors_check('https://a.example', True, 'https://a.example', 'include')[0])

    def test_samesite_does_not_separate_same_site_subdomains(self):
        r = model.cors(dict(model.PRESETS['reflect_lax']['fields'], sameSite='Strict', requests='https://old-promo.bookstore.example GET include'))
        self.assertEqual(r['metrics']['untrustedReadsWithCookie'], 1)

    def test_expected_json_is_current(self):
        exp = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))
        self.assertEqual(exp, json.loads(json.dumps(ex.demo())))


if __name__ == '__main__':
    unittest.main()
