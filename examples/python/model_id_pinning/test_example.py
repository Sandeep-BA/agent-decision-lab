"""Tests for resolved-model recording. Author: Sandeep Belgavi."""
import json, unittest
from pathlib import Path
import example as ex

EXPECTED = json.loads((Path(__file__).resolve().parent / 'expected.json').read_text(encoding='utf-8'))


class PinningTest(unittest.TestCase):
    def test_expected(self):
        self.assertEqual(ex.main(), EXPECTED)

    def test_alias_runs_are_not_comparable(self):
        self.assertEqual(EXPECTED['comparisons']['oct-alias vs nov-alias']['comparable'], 'no')

    def test_mixed_run_is_rejected_even_against_itself(self):
        r = EXPECTED['runs']['switch-midrun']
        self.assertEqual(ex.comparable(r, r)['comparable'], 'no')

    def test_each_provider_field(self):
        self.assertEqual(ex.resolved('openai', {'model': 'm-1', 'system_fingerprint': 'fp'}), ('m-1', 'fp'))
        self.assertEqual(ex.resolved('anthropic', {'model': 'm-2'}), ('m-2', None))
        self.assertEqual(ex.resolved('gemini', {'modelVersion': 'm-3'}), ('m-3', None))

    def test_missing_field_fails_loudly(self):
        for provider, body in [('openai', {}), ('gemini', {'model': 'wrong-field'}), ('other', {'model': 'x'})]:
            with self.subTest(provider=provider), self.assertRaises(ValueError):
                ex.resolved(provider, body)


if __name__ == '__main__':
    unittest.main()
