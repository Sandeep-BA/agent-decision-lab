"""Compare normalization methods on nine look-alike username pairs, then register them. Author: Sandeep Belgavi."""
import json
import sys
import unicodedata
import usernames as u


def main():
    out = {'python': '%d.%d' % sys.version_info[:2], 'unicode_version': unicodedata.unidata_version, 'pairs': {}}
    for label, a, b in u.PAIRS:
        out['pairs'][label] = dict(u.compare(a, b), a=ascii(a), b=ascii(b))
    out['register'] = u.register(['Jenya', 'jenya', 'José', 'José', 'Ｇｅｅｔｈａ', 'Geetha',
                                  'ﬁona', 'dіnky', 'dinky', 'hansi​ni'])
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
