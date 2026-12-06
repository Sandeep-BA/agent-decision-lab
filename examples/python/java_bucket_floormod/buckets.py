"""Port of Java String.hashCode and int remainder for bucket tests. Author: Sandeep Belgavi."""
MIN_INT = -2**31


def to_int32(x):
    x &= 0xFFFFFFFF
    return x - 2**32 if x >= 2**31 else x


def java_string_hash(s):
    h = 0
    for unit in _utf16_units(s):
        h = to_int32(31 * h + unit)
    return h


def _utf16_units(s):
    data = s.encode("utf-16-be")
    return [int.from_bytes(data[i:i + 2], "big") for i in range(0, len(data), 2)]


def java_rem(a, n):
    """Java % truncates toward zero, so the result has the sign of the dividend."""
    q = abs(a) // abs(n)
    r = abs(a) - q * abs(n)
    return -r if a < 0 else r


def java_abs(a):
    return a if a == MIN_INT else abs(a)


def legacy(key, n):
    return java_rem(java_abs(java_string_hash(key)), n)


def legacy_fixed(key, n):
    r = legacy(key, n)
    return r if r >= 0 else r + n


def floor_mod(key, n):
    return java_string_hash(key) % n          # Python % already has the sign of the divisor


def mask(key, n):
    return java_rem(java_string_hash(key) & 0x7FFFFFFF, n)
