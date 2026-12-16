"""Falsy-answer tests for a toy wrapper, plus an optional check of the installed SDK.
Author: Sandeep Belgavi. Run: python -m unittest -v"""
import importlib.util
import unittest

from presence import damaged_count, first_parsed, naive_wrapper, safe_wrapper

# schema type -> falsy answers to test, truthy control
TABLE = {'integer': ([0, 0.0], 7), 'boolean': ([False], True), 'string': ([''], 'x'),
         'array': ([[]], [3]), 'object': ([{}], {'a': 1})}


def canned(value):
    return lambda: [{'type': 'text', 'parsed': value}]


class FalsyAnswerTest(unittest.TestCase):
    def test_safe_wrapper_returns_every_falsy_answer_on_first_call(self):
        for kind, (falsy, truthy) in TABLE.items():
            for v in falsy + [truthy]:
                got, calls = safe_wrapper(canned(v), default='DEFAULT')
                self.assertEqual((got, type(got), calls), (v, type(v), 1), (kind, v))

    def test_naive_wrapper_loses_falsy_answers(self):
        for kind, (falsy, truthy) in TABLE.items():
            for v in falsy:
                got, calls = naive_wrapper(canned(v), default='DEFAULT')
                self.assertEqual((got, calls), ('DEFAULT', 3), (kind, v))  # retried and replaced
            self.assertEqual(naive_wrapper(canned(truthy), default='DEFAULT'), (truthy, 1))

    def test_missing_is_still_missing(self):
        got, calls = safe_wrapper(lambda: [{'type': 'text', 'text': 'no structured answer'}], default='DEFAULT')
        self.assertEqual((got, calls), ('DEFAULT', 3))
        self.assertFalse(first_parsed([]).present)

    def test_damaged_count_accepts_zero(self):
        self.assertEqual(damaged_count([{'type': 'text', 'parsed': 0}]), 0)
        with self.assertRaises(ValueError):
            damaged_count([{'type': 'text', 'text': 'none'}])


@unittest.skipUnless(importlib.util.find_spec('anthropic'), 'install requirements-2.18.0.txt or -2.19.0.txt to run')
class InstalledSdkTest(unittest.TestCase):
    def test_message_parsed_output_matches_block(self):
        import anthropic
        from sdk_probe import run
        rows = run()
        fixed = tuple(int(x) for x in anthropic.__version__.split('.')[:2]) >= (2, 19)
        for r in rows:
            if fixed:
                self.assertEqual(r['message_parsed_output'], r['block_parsed_output'], r)
            elif not r['block_parsed_output']:
                self.assertIsNone(r['message_parsed_output'], r)  # the 2.18.0 behaviour


if __name__ == '__main__':
    unittest.main()
