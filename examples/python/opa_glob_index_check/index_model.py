"""A simplified model of the OPA 1.23.2 glob.match index disagreement.

Author: Sandeep Belgavi. This is NOT OPA's code. It reproduces the outcome the
real binaries showed (see recorded_*.json): before 1.23.3 the rule index split
the input value treating a backslash as an escape, while the builtin split on
every delimiter. When the two splits differ in length, the index never offers
the rule to evaluation, so a deny that would have matched is skipped.
"""
import fnmatch


def builtin_split(value, delimiters):
    """Split on every delimiter; a backslash is an ordinary character."""
    parts, cur = [], ''
    for ch in value:
        if ch in delimiters:
            parts.append(cur)
            cur = ''
        else:
            cur += ch
    parts.append(cur)
    return parts


def escaped_split(value, delimiters):
    """Split as the 1.23.2 index did: a backslash keeps the next character."""
    parts, cur, i = [], '', 0
    while i < len(value):
        ch = value[i]
        if ch == '\\' and i + 1 < len(value):
            cur += value[i:i + 2]
            i += 2
            continue
        if ch in delimiters:
            parts.append(cur)
            cur = ''
        else:
            cur += ch
        i += 1
    parts.append(cur)
    return parts


def segments_match(pattern_parts, value_parts):
    if len(pattern_parts) != len(value_parts):
        return False
    return all(fnmatch.fnmatchcase(v, p) for p, v in zip(pattern_parts, value_parts))


def decide(pattern, value, delimiters=('.',), version='1.23.2'):
    """Return a trace dict: builtin result, index result and the final decision."""
    delimiters = tuple(delimiters) or ('.',)  # [] means the default dot
    pat = builtin_split(pattern, delimiters)
    b_parts = builtin_split(value, delimiters)
    builtin = segments_match(pat, b_parts)
    i_parts = escaped_split(value, delimiters) if version == '1.23.2' else b_parts
    offered = segments_match(pat, i_parts) or not builtin
    fired = builtin and offered
    return {
        'value': value,
        'builtin_segments': b_parts,
        'index_segments': i_parts,
        'builtin': builtin,
        'rule_offered': offered,
        'deny': fired,
        'bypass': builtin and not fired,
    }


if __name__ == '__main__':
    rows = [
        ('*.exe', 'setup.exe', ['.']),
        ('*.exe', 'setup\\.exe', ['.']),
        ('*.exe', 'a\\b.exe', ['.']),
        ('*.exe', 'setup.ex\\e', ['.']),
        ('bin.*.sh', 'bin.tool\\.sh', ['.']),
        ('bin.*.sh', 'bin\\.tool.sh', ['.']),
        ('etc:*:conf', 'etc:x\\:conf', [':']),
    ]
    print(f"{'pattern':<11} {'value':<14} {'builtin':<8} {'1.23.2':<8} 1.23.3")
    for p, v, d in rows:
        old = decide(p, v, d, '1.23.2')
        new = decide(p, v, d, '1.23.3')
        name = lambda r: 'deny' if r['deny'] else ('BYPASS' if r['bypass'] else 'allow')
        print(f"{p:<11} {v:<14} {str(old['builtin']).lower():<8} {name(old):<8} {name(new)}")
