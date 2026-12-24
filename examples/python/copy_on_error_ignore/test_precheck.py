"""Tests for precheck.py against the PostgreSQL 18.4 measurements. Author: Sandeep Belgavi. Run: python -m unittest -v"""
import json
import unittest
from pathlib import Path

from precheck import SAMPLE, classify, split_for_copy

HERE = Path(__file__).resolve().parent
MEASURED = json.loads((HERE / 'pg_measured.json').read_text())
GOOD = 'ORD-801,Geetha,2,2026-12-20,Atlas\n'
ROWS = {
    'not an integer': 'ORD-802,Jenya,two,2026-12-20,Poems\n',
    'invalid date': 'ORD-803,Tanishka,1,2026-13-40,Garden\n',
    'too long for varchar(12)': 'ORD-804,Dinky,1,2026-12-20,An extremely long title\n',
    'extra column': 'ORD-805,Hansini,1,2026-12-20,Atlas,extra\n',
    'missing column': 'ORD-806,Geetha,1,2026-12-20\n',
    'NOT NULL violation (empty customer)': 'ORD-807,,1,2026-12-20,Atlas\n',
    'CHECK violation (quantity 0)': 'ORD-808,Jenya,0,2026-12-20,Atlas\n',
    'duplicate primary key': 'ORD-801,Jenya,1,2026-12-20,Atlas\n',
    'unterminated quote': 'ORD-809,"Tanishka,1,2026-12-20,Atlas\n',
}


class AgreesWithPostgres(unittest.TestCase):
    def test_every_measured_row(self):
        self.assertEqual(MEASURED['server'], '18.4')
        for name, line in ROWS.items():
            measured = MEASURED['single'][name]['ignore']
            predicted = classify(GOOD + line)[1]['verdict']
            want = 'abort' if 'error' in measured else 'skip'
            self.assertEqual(predicted, want, name)
            if want == 'skip':
                self.assertEqual(measured['loaded'], 1)

    def test_skipped_rows_load_with_ignore_but_fail_with_stop(self):
        for name in ('not an integer', 'invalid date', 'too long for varchar(12)'):
            self.assertIn('error', MEASURED['single'][name]['stop'], name)

    def test_reject_limit_and_silent(self):
        lim = MEASURED['limits']
        self.assertEqual(lim['on_error ignore']['loaded'], 2)
        self.assertIn('REJECT_LIMIT (2)', lim['on_error ignore, reject_limit 2']['error'])
        self.assertEqual(lim['on_error ignore, reject_limit 3']['loaded'], 2)
        self.assertEqual(lim['on_error ignore, log_verbosity silent']['notices'], [])

    def test_precheck_then_copy_loads(self):
        r = MEASURED['precheck_then_copy']
        self.assertEqual((r['quarantined'], r['loaded']), (6, 2))


class Precheck(unittest.TestCase):
    def test_sample_split(self):
        safe, quarantine = split_for_copy(SAMPLE)
        self.assertEqual(len(safe.splitlines()), 5)
        self.assertEqual([q['line'] for q in quarantine], [5, 6, 7, 8, 9, 10])

    def test_quoted_empty_is_not_null(self):
        self.assertEqual(classify('ORD-900,"",1,2026-12-20,Atlas\n')[0]['verdict'], 'load')
        self.assertEqual(classify('ORD-900,,1,2026-12-20,Atlas\n')[0]['verdict'], 'abort')

    def test_existing_keys(self):
        self.assertEqual(classify(GOOD, existing_keys={'ORD-801'})[0]['verdict'], 'abort')

    def test_conversion_error_wins_over_constraint(self):
        # A row with a bad integer and an empty customer is skipped: conversion fails first.
        self.assertEqual(classify('ORD-901,,x,2026-12-20,Atlas\n')[0]['verdict'], 'skip')


if __name__ == '__main__':
    unittest.main()
