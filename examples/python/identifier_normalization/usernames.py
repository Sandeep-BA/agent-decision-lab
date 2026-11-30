"""Canonical keys for usernames: what NFC, NFKC, lower-casing and casefold merge, and an RFC 8265 sketch.

Author: Sandeep Belgavi. Original teaching example; synthetic names only.

username_key() follows the order of the RFC 8265 UsernameCaseMapped profile: width mapping,
a check against the PRECIS IdentifierClass, lower-casing, NFC and a non-empty check. The class
check here is an approximation (see LIMITS); the Bidi Rule is not implemented, so strings with
right-to-left characters are rejected rather than checked.
"""
import sqlite3
import unicodedata

LIMITS = ('identifier_class_ok() approximates the PRECIS IdentifierClass with general categories, printable ASCII, '
          'the HasCompat test and default-ignorable characters; it does not implement the full derived property '
          'table, contextual rules or the Bidi Rule. Use a maintained PRECIS implementation in production.')
LETTER_DIGITS = {'Ll', 'Lu', 'Lo', 'Nd', 'Lm', 'Mn', 'Mc'}


def width_map(s):
    out = []
    for ch in s:
        d = unicodedata.decomposition(ch)
        if d.startswith('<wide>') or d.startswith('<narrow>'):
            out.append(''.join(chr(int(h, 16)) for h in d.split()[1:]))
        else:
            out.append(ch)
    return ''.join(out)


def default_ignorable(ch):
    cp = ord(ch)
    return unicodedata.category(ch) == 'Cf' or 0x180B <= cp <= 0x180F or 0xFE00 <= cp <= 0xFE0F or cp == 0x034F


def identifier_class_ok(s):
    """Returns (ok, reason). Approximation of RFC 8264 IdentifierClass for illustration."""
    for ch in s:
        cp = ord(ch)
        if unicodedata.bidirectional(ch) in ('R', 'AL'):
            return False, 'right-to-left code point U+%04X (Bidi Rule not implemented here)' % cp
        if 0x21 <= cp <= 0x7E:
            continue
        if ch.isspace():
            return False, 'space U+%04X' % cp
        if default_ignorable(ch):
            return False, 'default-ignorable U+%04X' % cp
        if unicodedata.normalize('NFKC', ch) != ch:   # RFC 8264 HasCompat: toNFKC(cp) != cp, canonical singletons included
            return False, 'compatibility character U+%04X (HasCompat)' % cp
        if unicodedata.category(ch) not in LETTER_DIGITS:
            return False, 'disallowed category %s at U+%04X' % (unicodedata.category(ch), cp)
    return True, ''


def username_key(s):
    """Returns the canonical key, or raises ValueError with the reason the name is not allowed."""
    prepared = width_map(s)
    ok, reason = identifier_class_ok(prepared)
    if not ok:
        raise ValueError(reason)
    key = unicodedata.normalize('NFC', prepared.lower())
    if not key:
        raise ValueError('empty after enforcement')
    return key


METHODS = {
    'exact': lambda s: s,
    'nfc': lambda s: unicodedata.normalize('NFC', s),
    'nfkc': lambda s: unicodedata.normalize('NFKC', s),
    'lower_nfc': lambda s: unicodedata.normalize('NFC', s.lower()),
    'nfkc_casefold': lambda s: unicodedata.normalize('NFKC', unicodedata.normalize('NFKC', s).casefold()),
}

PAIRS = [
    ('case', 'Jenya', 'jenya'),
    ('fullwidth', 'Geetha', 'Ｇｅｅｔｈａ'),
    ('decomposed accent', 'José', 'José'),
    ('angstrom sign', 'Åsa', 'Åsa'),
    ('ligature', 'fiona', 'ﬁona'),
    ('sharp s', 'strasse', 'straße'),
    ('cyrillic i', 'dinky', 'dіnky'),
    ('zero-width space', 'hansini', 'hansi​ni'),
    ('trailing space', 'tanishka', 'tanishka '),
]


def compare(a, b):
    row = {}
    for name, f in METHODS.items():
        row[name] = f(a) == f(b)
    try:
        ka = username_key(a)
        try:
            row['rfc8265_sketch'] = 'same key' if username_key(b) == ka else 'different keys'
        except ValueError as e:
            row['rfc8265_sketch'] = 'second rejected: ' + str(e)
    except ValueError as e:
        row['rfc8265_sketch'] = 'first rejected: ' + str(e)
    return row


def register(names):
    """Registers names in SQLite with a unique index on the canonical key. Returns per-name outcomes."""
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE users (id INTEGER PRIMARY KEY, display_name TEXT NOT NULL, username_key TEXT NOT NULL)')
    con.execute('CREATE UNIQUE INDEX users_key ON users (username_key)')
    out = []
    for n in names:
        try:
            k = username_key(n)
            con.execute('INSERT INTO users (display_name, username_key) VALUES (?, ?)', (n, k))
            out.append((ascii(n), 'registered'))
        except ValueError as e:
            out.append((ascii(n), 'rejected: ' + str(e)))
        except sqlite3.IntegrityError:
            out.append((ascii(n), 'duplicate of an existing account'))
    con.close()
    return out
