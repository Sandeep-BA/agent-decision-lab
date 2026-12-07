"""Kubernetes resource quantity parsing, following apimachinery's suffix table. Author: Sandeep Belgavi.

Written from k8s.io/apimachinery v0.37.0 pkg/api/resource (suffix.go,
quantity.go). Independent code: it predicts what the server accepts, so test
it against `kubectl apply --dry-run=server` before trusting it for new cases.
"""
import re
from decimal import Decimal, ROUND_CEILING

BINARY = {"Ki": 2 ** 10, "Mi": 2 ** 20, "Gi": 2 ** 30, "Ti": 2 ** 40, "Pi": 2 ** 50, "Ei": 2 ** 60}
DECIMAL = {"n": Decimal("1e-9"), "u": Decimal("1e-6"), "m": Decimal("1e-3"), "": Decimal(1), "k": Decimal("1e3"),
           "M": Decimal("1e6"), "G": Decimal("1e9"), "T": Decimal("1e12"), "P": Decimal("1e15"), "E": Decimal("1e18")}
NUMBER = re.compile(r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+))(.*)$")
EXPONENT = re.compile(r"^[eE]([+-]?\d+)$")


class QuantityError(ValueError):
    pass


def parse(text):
    """Return (value as Decimal, family, suffix). Raises QuantityError like the server would."""
    return parse_raw(text)[1:]


def parse_raw(text):
    """Return (value before rounding, value after rounding, family, suffix)."""
    if not isinstance(text, str):
        text = str(text)
    m = NUMBER.match(text)
    if not m:
        raise QuantityError(f"{text!r}: quantities must match the regular expression of a number with an optional suffix")
    number, suffix = Decimal(m.group(1)), m.group(2)
    if suffix in BINARY:
        family, value = "binary", number * BINARY[suffix]
    elif suffix in DECIMAL:
        family, value = "decimal", number * DECIMAL[suffix]
    elif EXPONENT.match(suffix):
        family, value = "exponent", number * (Decimal(10) ** int(EXPONENT.match(suffix).group(1)))
    else:
        raise QuantityError(f"{text!r}: unknown suffix {suffix!r}")
    # Precision is limited to milli units; finer values round up (away from zero for positives).
    rounded = value.quantize(Decimal("0.001"), rounding=ROUND_CEILING)
    return value, rounded, family, suffix


def integer_value(text):
    """Quantity.Value(): the integer value, rounded up."""
    return int(parse(text)[0].to_integral_value(rounding=ROUND_CEILING))


def binary_hint(value):
    for name in ("Gi", "Mi", "Ki"):
        unit = BINARY[name]
        if value >= unit:
            return f"{value / unit:.3f}".rstrip("0").rstrip(".") + name
    return f"{value} bytes"
