"""Tests for lengths.py. Author: Sandeep Belgavi. Run: python -m unittest -v

The PostgreSQL tests run only when DATABASE_URL points at a disposable database; they
create and drop the table case_note there.
"""
import os
import sqlite3
import unittest

from lengths import LIMIT, SUMMARIES, agent_turn, checked_sqlite, postgres_paths, sizes, sqlite_path, tool_boundary

DSN = os.environ.get('DATABASE_URL')


class Offline(unittest.TestCase):
    def test_lengths_are_characters_not_bytes(self):
        s = sizes()
        self.assertEqual(s['accented'], (58, 61))
        self.assertEqual(s['kannada script'], (48, 116))
        self.assertEqual(s['long'][0], 107)

    def test_schema_rejects_what_the_column_cannot_hold(self):
        self.assertEqual(tool_boundary(SUMMARIES['long']), 'rejected: maxLength 60')
        self.assertEqual(tool_boundary(SUMMARIES['trailing spaces']), 'rejected: maxLength 60')
        self.assertEqual(tool_boundary(SUMMARIES['kannada script']), 'accepted')

    def test_sqlite_ignores_the_declared_length(self):
        self.assertEqual(sqlite_path(SUMMARIES['long']), 'stored 107 chars')

    def test_typed_tool_returns_an_error_the_agent_can_use(self):
        con = checked_sqlite()
        r = agent_turn(con, 'CASE-9561', SUMMARIES['long'])
        self.assertEqual(r, {'ok': False, 'error': 'too_long', 'field': 'summary', 'limit': LIMIT, 'length': 107, 'unit': 'characters'})
        self.assertEqual(con.execute('SELECT count(*) FROM case_note').fetchone()[0], 0)
        retry = SUMMARIES['long'][:LIMIT]
        self.assertEqual(agent_turn(con, 'CASE-9561', retry), {'ok': True, 'stored': LIMIT})

    def test_check_constraint_stops_other_writers(self):
        con = checked_sqlite()
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute('INSERT INTO case_note VALUES (?, ?)', ('CASE-9561', SUMMARIES['long']))


@unittest.skipUnless(DSN, 'set DATABASE_URL to a disposable PostgreSQL database')
class Postgres(unittest.TestCase):
    def test_bound_parameter_errors_and_cast_cuts(self):
        r = postgres_paths(SUMMARIES['long'], DSN)
        self.assertEqual(r, {'bound parameter': 'error 22001', 'explicit cast': 'stored 60 chars, cut'})

    def test_trailing_spaces_are_cut_without_an_error(self):
        r = postgres_paths(SUMMARIES['trailing spaces'], DSN)
        self.assertEqual(r['bound parameter'], 'stored 60 chars, cut')

    def test_multibyte_text_fits_by_characters(self):
        r = postgres_paths(SUMMARIES['kannada script'], DSN)
        self.assertEqual(r['bound parameter'], 'stored 48 chars')


if __name__ == '__main__':
    unittest.main()
