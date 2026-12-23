"""Where a legacy column length limit shows up when an agent writes text. Author: Sandeep Belgavi.

The same five agent-written case summaries for Belgavi's Book Store go through four write
paths: PostgreSQL with a bound parameter, PostgreSQL with an explicit ::varchar(60) cast,
SQLite with the same DDL, and a tool boundary that validates the JSON Schema of the tool
(maxLength 60) before any SQL runs.
"""
import os
import sqlite3

import jsonschema

LIMIT = 60
SUMMARIES = {
    'short': 'Refund approved for CASE-9560, two damaged copies.',
    'long': 'Refund approved for CASE-9561 after Geetha reported that both copies of the atlas arrived with torn covers.',
    'trailing spaces': 'Refund approved for CASE-9562, one damaged copy.' + ' ' * 30,
    'accented': 'Remboursement accordé pour CASE-9563, deux copies abîmées.',
    'kannada script': 'CASE-9564 ಪುಸ್ತಕ ಹಾನಿಯಾಗಿದೆ, ಹಣ ಹಿಂತಿರುಗಿಸಲಾಗಿದೆ',
}
TOOL_SCHEMA = {
    'type': 'object',
    'properties': {'case_id': {'type': 'string'}, 'summary': {'type': 'string', 'maxLength': LIMIT}},
    'required': ['case_id', 'summary'],
    'additionalProperties': False,
}


def sizes():
    return {k: (len(v), len(v.encode('utf-8'))) for k, v in SUMMARIES.items()}


def tool_boundary(text):
    try:
        jsonschema.validate({'case_id': 'CASE-9560', 'summary': text}, TOOL_SCHEMA)
        return 'accepted'
    except jsonschema.ValidationError as e:
        return 'rejected: ' + e.validator + ' ' + str(e.validator_value)


def sqlite_path(text):
    con = sqlite3.connect(':memory:')
    con.execute(f'CREATE TABLE case_note (case_id TEXT PRIMARY KEY, summary VARCHAR({LIMIT}))')
    con.execute('INSERT INTO case_note VALUES (?, ?)', ('CASE-9560', text))
    stored = con.execute('SELECT summary FROM case_note').fetchone()[0]
    return 'stored %d chars' % len(stored)


def postgres_paths(text, dsn):
    import psycopg
    out = {}
    with psycopg.connect(dsn, autocommit=True) as con:
        con.execute('DROP TABLE IF EXISTS case_note')
        con.execute(f'CREATE TABLE case_note (case_id text PRIMARY KEY, summary varchar({LIMIT}))')
        for name, sql in (('bound parameter', 'INSERT INTO case_note VALUES (%s, %s)'),
                          ('explicit cast', f'INSERT INTO case_note VALUES (%s, %s::varchar({LIMIT}))')):
            con.execute('DELETE FROM case_note')
            try:
                con.execute(sql, ('CASE-9560', text))
                stored = con.execute('SELECT summary FROM case_note').fetchone()[0]
                out[name] = 'stored %d chars' % len(stored) + ('' if stored == text else ', cut')
            except psycopg.Error as e:
                out[name] = 'error ' + e.sqlstate
    return out


class SummaryTooLong(ValueError):
    """A typed error the agent can act on: which field, the limit, the length and the unit."""

    def __init__(self, field, limit, length):
        super().__init__(f'{field} has {length} characters; the limit is {limit} characters')
        self.detail = {'error': 'too_long', 'field': field, 'limit': limit, 'length': length, 'unit': 'characters'}


def save_summary(con, case_id, text):
    """The tool the agent calls. It checks the limit itself, in the unit the column uses, before any SQL.

    Trailing spaces are not trimmed here: a silent change to what the agent wrote is the bug
    this example is about. The table also carries a CHECK so that writers other than this
    tool hit the same limit (SQLite does not enforce VARCHAR(n) on its own).
    """
    if len(text) > LIMIT:
        raise SummaryTooLong('summary', LIMIT, len(text))
    con.execute('INSERT OR REPLACE INTO case_note VALUES (?, ?)', (case_id, text))
    return {'ok': True, 'stored': len(text)}


def checked_sqlite():
    con = sqlite3.connect(':memory:')
    con.execute(f'CREATE TABLE case_note (case_id TEXT PRIMARY KEY, summary TEXT CHECK (length(summary) <= {LIMIT}))')
    return con


def agent_turn(con, case_id, text):
    """One tool call as an agent loop sees it: a result, or an error object it can retry from."""
    try:
        return save_summary(con, case_id, text)
    except SummaryTooLong as e:
        return {'ok': False, **e.detail}


def main():
    dsn = os.environ.get('DATABASE_URL')
    for k, (chars, nbytes) in sizes().items():
        row = {'chars': chars, 'utf8_bytes': nbytes, 'tool schema': tool_boundary(SUMMARIES[k]), 'sqlite': sqlite_path(SUMMARIES[k])}
        if dsn:
            row.update({'postgres ' + n: v for n, v in postgres_paths(SUMMARIES[k], dsn).items()})
        print(f'{k:18}', row)
    con = checked_sqlite()
    for k in ('long', 'trailing spaces', 'kannada script'):
        print(f'typed tool, {k:15}', agent_turn(con, 'CASE-9560', SUMMARIES[k]))


if __name__ == '__main__':
    main()
