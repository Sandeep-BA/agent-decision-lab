"""Author: Sandeep Belgavi. Run with: python -m unittest -v"""
import asyncio
import unittest
from importlib.metadata import version

from rules_check import READ, RULES, build, outcome
from pydantic_ai_harness.permissions import PermissionRule

GUARDED = tuple(int(p) for p in version('pydantic-ai-harness').split('.')[:2]) >= (0, 83)


def result(name):
    return asyncio.run(outcome(*next((r, c) for n, r, c in RULES if n == name)))


class Rules(unittest.TestCase):
    def test_the_right_name_denies_on_both_releases(self):
        self.assertEqual(result('right name'), 'denied')

    def test_misspelled_argument(self):
        self.assertEqual(result('misspelled name'), 'denied' if GUARDED else 'TOOL RAN')

    def test_integer_argument(self):
        self.assertEqual(result('integer argument'), 'UserError before any call' if GUARDED else 'TOOL RAN')

    def test_what_neither_release_catches(self):
        for name in ('misspelled, all tools', 'misspelled tool', 'two tools, one has it'):
            self.assertEqual(result(name), 'TOOL RAN', name)

    def test_the_guard_denies_every_call_not_just_private_ones(self):
        rule = PermissionRule('deny', tools=['read_case_file'], args={'file_path': 'private/**'})
        public = ('read_case_file', {'path': 'public/CASE-9422.txt'})
        self.assertEqual(asyncio.run(outcome(rule, public)), 'denied' if GUARDED else 'TOOL RAN')

    def test_an_unrelated_path_still_runs_with_the_right_name(self):
        rule = PermissionRule('deny', tools=['read_case_file'], args={'path': 'private/**'})
        self.assertEqual(asyncio.run(outcome(rule, ('read_case_file', {'path': 'public/a.txt'}))), 'TOOL RAN')


if __name__ == '__main__':
    unittest.main()
