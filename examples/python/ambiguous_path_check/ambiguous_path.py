"""Ambiguous request path check, ported to Python from Quarkus 3.40.2.1 HttpSecurityUtils.

Author: Sandeep Belgavi. Original port written from the published Java source (Apache-2.0 project);
no Quarkus code is copied verbatim. Usage: python ambiguous_path.py [path ...]
"""
import json
import sys


def strip_matrix(path: str) -> str:
    """Remove everything from a ';' to the next '/', like pathWithoutMatrixParams."""
    if ';' not in path:
        return path
    out, in_matrix = [], False
    for c in path:
        if c == ';':
            in_matrix = True
        elif c == '/':
            in_matrix = False
            out.append(c)
        elif not in_matrix:
            out.append(c)
    return ''.join(out)


def _hex(b: int) -> int:
    c = chr(b)
    if '0' <= c <= '9':
        return b - 48
    if 'a' <= c <= 'f':
        return b - 87
    if 'A' <= c <= 'F':
        return b - 55
    return -1


def decode_once(path: str, keep_slash: bool) -> str:
    """One pass of percent-decoding over UTF-8 bytes; malformed sequences stay as they are."""
    if '%' not in path:
        return path
    data, out, i, changed = path.encode('utf-8'), bytearray(), 0, False
    while i < len(data):
        b = data[i]
        if b == 0x25 and i + 2 < len(data):
            hi, lo = _hex(data[i + 1]), _hex(data[i + 2])
            if hi >= 0 and lo >= 0:
                val = (hi << 4) | lo
                if val == 0x2F and keep_slash:
                    out += data[i:i + 3]
                else:
                    out.append(val)
                    changed = True
                i += 3
                continue
        out.append(b)
        i += 1
    return out.decode('utf-8', errors='replace') if changed else path


def full_decode(path: str, keep_slash: bool) -> str:
    """Decode until the string stops changing, so double encoding is caught."""
    while '%' in path:
        nxt = decode_once(path, keep_slash)
        if nxt == path:
            break
        path = nxt
    return path


def unsafe(path: str) -> bool:
    """True if the path has a '.' or '..' segment, a backslash or a NUL."""
    if '\0' in path or '\\' in path:
        return True
    return any(seg in ('.', '..') for seg in path.split('/'))


def has_encoded_slash(path: str) -> bool:
    i = path.find('%')
    while 0 <= i and i + 2 < len(path):
        if path[i + 1] == '2' and path[i + 2] in 'Ff':
            return True
        i = path.find('%', i + 1)
    return False


def contains_encoded_semicolon(path: str) -> bool:
    if '%' not in path:
        return False
    return ';' in full_decode(strip_matrix(path), True)


def is_ambiguous(path: str) -> bool:
    if '%' not in path and ';' not in path and '\\' not in path:
        return False
    if ';' in path and has_encoded_slash(path):
        return True
    a = full_decode(strip_matrix(path), keep_slash=False)
    b = strip_matrix(full_decode(path, keep_slash=False))
    return unsafe(a) or unsafe(b)


if __name__ == '__main__':
    paths = sys.argv[1:] or ['/api/users/..;/orders', '/files/a%2Fb', '/api/admin/..%3B/public']
    print(json.dumps({p: ('reject 400' if is_ambiguous(p) else 'allow') for p in paths}, indent=1))
