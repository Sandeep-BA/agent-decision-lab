"""Containment checks for Windows paths and what an ignore filter does when they say "outside".

Author: Sandeep Belgavi. Original teaching example; synthetic paths only.

It uses ntpath, so the Windows rules apply on any operating system. Three containment checks:
  case_sensitive  normpath, then equality or a separator-terminated prefix, comparing exactly
                  (the shape of a check that treats c:\\users and C:\\Users as different)
  lowercased      the same after lower-casing both sides (the shape of the gemini-cli fix)
  pure_windows    pathlib.PureWindowsPath.is_relative_to after normpath (case-insensitive)
and two ignore filters built on a relative-path helper that returns None for "not inside":
  fail_open       None means "no rule matched", so the file is processed
  fail_closed     None means "refuse": the file is neither read nor sent anywhere
"""
import fnmatch
import ntpath
from pathlib import PureWindowsPath


def _prep(p):
    return ntpath.normpath(p)


def contains_case_sensitive(path, root):
    p, r = _prep(path), _prep(root)
    rs = r if r.endswith('\\') else r + '\\'
    return p == r or p.startswith(rs)


def contains_lowercased(path, root):
    p, r = _prep(path).lower(), _prep(root).lower()
    rs = r if r.endswith('\\') else r + '\\'
    return p == r or p.startswith(rs)


def contains_pure_windows(path, root):
    return PureWindowsPath(_prep(path)).is_relative_to(PureWindowsPath(_prep(root)))


def contains_prefix_only(path, root):
    """A common bug: a prefix test without the separator. /shop-old starts with /shop."""
    return _prep(path).lower().startswith(_prep(root).lower())


CHECKS = {'case_sensitive': contains_case_sensitive, 'lowercased': contains_lowercased,
          'pure_windows': contains_pure_windows, 'prefix_only': contains_prefix_only}


def relative_inside(path, root, check):
    if not CHECKS[check](path, root):
        return None
    return ntpath.relpath(_prep(path), _prep(root)).replace('\\', '/') if check != 'case_sensitive' else \
        _prep(path)[len(_prep(root)):].lstrip('\\').replace('\\', '/')


def ignored(rel, rules):
    rel_l = rel.lower()
    for rule in rules:
        rule_l = rule.lower()
        if rule_l.endswith('/') and (rel_l + '/').startswith(rule_l):
            return True
        if fnmatch.fnmatchcase(rel_l, rule_l) or fnmatch.fnmatchcase(rel_l.rsplit('/', 1)[-1], rule_l):
            return True
    return False


def decide(path, root, rules, check, mode):
    """Returns 'skip (ignored)', 'process' or 'refuse (outside workspace)'."""
    rel = relative_inside(path, root, check)
    if rel is None:
        return 'process' if mode == 'fail_open' else 'refuse (outside workspace)'
    return 'skip (ignored)' if ignored(rel, rules) else 'process'


ROOT = 'C:\\Users\\Geetha\\shop'          # as reported by the process working directory
RULES = ['.env', 'secrets/', '*.pem']
PATHS = [
    ('same case, ignored file', 'C:\\Users\\Geetha\\shop\\.env'),
    ('editor casing, ignored file', 'c:\\users\\geetha\\shop\\.env'),
    ('editor casing, ignored folder', 'c:\\Users\\Geetha\\shop\\secrets\\api.txt'),
    ('editor casing, ordinary file', 'c:\\Users\\Geetha\\shop\\src\\cart.py'),
    ('sibling folder with the same prefix', 'C:\\Users\\Geetha\\shop-old\\server.pem'),
    ('dot-dot out of the root', 'c:\\users\\geetha\\shop\\..\\notes\\todo.txt'),
]


def table(mode='fail_open'):
    rows = []
    for label, path in PATHS:
        row = {'case': label}
        for check in CHECKS:
            row[check] = decide(path, ROOT, RULES, check, mode)
        rows.append(row)
    return rows
