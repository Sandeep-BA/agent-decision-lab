"""A search tool that compiles agent text into a safe SQLite FTS5 query.

Author: Sandeep Belgavi. Synthetic Belgavi's Book Store help-desk cases; standard library only.
The raw form passes the agent's text to MATCH, as many first versions of a search tool do.
The compiled form keeps words only, quotes each one, joins them with an operator the tool
chooses, and restricts the match to the columns the tool owns.
"""
import json
import re
import sqlite3
import sys

CASES = [
    ('CASE-4101', 'Refund for a damaged hardcover', 'Geetha asked for a refund because the hardcover arrived damaged.', 'chargeback opened by the card issuer'),
    ('CASE-4102', 'Late delivery of a garden book', 'Jenya reported that the garden book was late and asked about the refund policy.', ''),
    ('CASE-4103', 'Gift wrap request', 'Tanishka wants gift wrap for a poetry collection.', ''),
    ('CASE-4104', 'Return of a duplicate order', 'Dinky ordered the same atlas twice and wants to return one copy.', ''),
    ('CASE-4105', 'Refund policy question', 'Hansini asked whether a refund is possible after thirty days.', ''),
    ('CASE-4106', 'C++ primer out of stock', 'A customer asked when the C++ primer will be back in stock.', ''),
]
OWNED_COLUMNS = ('title', 'body')       # staff_note is indexed for staff search, never for the agent
WORD = re.compile(r'\w+', re.UNICODE)
MAX_TERMS = 8


class QueryRejected(ValueError):
    """Typed error the agent can read: the text held no searchable word."""


def compile_fts5(text, mode='all', prefix=False):
    """Return an FTS5 expression built only from words in text.

    mode is a tool parameter ('all' or 'any'); the words OR, AND, NOT and NEAR in the text are
    searched as words, never as operators. prefix=True adds * to the last word only.
    """
    if mode not in ('all', 'any'):
        raise ValueError('mode must be all or any')
    words = WORD.findall(text.lower())[:MAX_TERMS]
    if not words:
        raise QueryRejected('no searchable word in the query')
    terms = ['"' + w + '"' for w in words]   # \w+ cannot contain a double quote
    if prefix:
        terms[-1] += ' *'
    joined = (' AND ' if mode == 'all' else ' OR ').join(terms)
    return '{' + ' '.join(OWNED_COLUMNS) + '} : (' + joined + ')'


def open_db():
    db = sqlite3.connect(':memory:')
    db.execute('CREATE VIRTUAL TABLE cases USING fts5(id UNINDEXED, title, body, staff_note)')
    db.executemany('INSERT INTO cases VALUES (?, ?, ?, ?)', CASES)
    return db


def search_raw(db, text):
    try:
        return sorted(r[0] for r in db.execute('SELECT id FROM cases WHERE cases MATCH ?', (text,)))
    except sqlite3.OperationalError as e:
        return 'error: ' + str(e)


def search(db, text, mode='all', prefix=False):
    expr = compile_fts5(text, mode, prefix)
    return sorted(r[0] for r in db.execute('SELECT id FROM cases WHERE cases MATCH ?', (expr,)))


QUERIES = ['refund damaged', 'refund OR gift', 'refund NOT damaged', 'title:gift', 'refund*',
           'NEAR(refund policy, 3)', "don't refund", 'refund "policy', 'C++ primer', 'refund -damaged',
           'body:refund', 'garden book or atlas', 'chargeback', 'staff_note:chargeback']


def main(argv):
    db = open_db()
    rows = []
    for q in QUERIES:
        rows.append({'query': q, 'raw': search_raw(db, q), 'compiled': search(db, q), 'expr': compile_fts5(q)})
    if argv and argv[0] == '--json':
        print(json.dumps(rows, indent=1))
        return
    print('sqlite', sqlite3.sqlite_version)
    for r in rows:
        print(f"{r['query']:<24} raw={r['raw']!s:<52} compiled={r['compiled']}")
    print('any mode, "refund gift":', search(db, 'refund gift', mode='any'))
    print('prefix, "refu":', search(db, 'refu', prefix=True))


if __name__ == '__main__':
    main(sys.argv[1:])
