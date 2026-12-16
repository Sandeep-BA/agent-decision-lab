"""Numeric test helpers from the guide. Author: Sandeep Belgavi."""
import math


def close(a: float, b: float, n_terms: int, scale: float = 1.0) -> bool:
    """Tolerance that grows with the number of rounded operations, not a magic constant.

    scale is the sum of the absolute values of the terms, which bounds cancellation.
    """
    eps = 2.0 ** -52
    return math.isclose(a, b, rel_tol=4 * n_terms * eps, abs_tol=4 * n_terms * eps * scale)


def safe_hypot_diff(x: float, y: float) -> float:
    """sqrt(x*x - y*y) that cannot return NaN from rounding alone."""
    d = (x - y) * (x + y)  # better conditioned than x*x - y*y
    return math.sqrt(max(d, 0.0))
