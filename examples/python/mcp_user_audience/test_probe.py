"""Tests for probe.py. Author: Sandeep Belgavi. Run: python -m unittest -v

The expected values depend on the installed pydantic-ai version; tests for the other
version are skipped.
"""
import unittest

import pydantic_ai

from probe import run

VERSION = tuple(int(x) for x in pydantic_ai.__version__.split('.')[:2])


class Audience(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run()

    def test_blocks_for_the_model_always_reach_it(self):
        for label in ('none', 'assistant', 'both'):
            self.assertTrue(self.r['reached_model'][label], label)

    @unittest.skipUnless(VERSION >= (2, 84), 'needs pydantic-ai 2.84.0 or newer')
    def test_user_only_and_empty_audience_are_withheld(self):
        self.assertFalse(self.r['reached_model']['user'])
        self.assertFalse(self.r['reached_model']['empty'])

    @unittest.skipUnless(VERSION >= (2, 84), 'needs pydantic-ai 2.84.0 or newer')
    def test_user_only_block_is_kept_for_the_application(self):
        self.assertEqual(self.r['user_content_in_metadata'], ['For Geetha in the help-desk app: customer phone 555-0142.'])

    @unittest.skipUnless(VERSION < (2, 84), 'shows the behaviour before 2.84.0')
    def test_before_2_84_every_block_reaches_the_model(self):
        self.assertTrue(all(self.r['reached_model'].values()))
        self.assertIsNone(self.r['user_content_in_metadata'])


if __name__ == '__main__':
    unittest.main()
