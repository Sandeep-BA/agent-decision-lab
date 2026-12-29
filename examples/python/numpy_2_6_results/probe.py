"""Calls that return another result, or a new error, in NumPy 2.6. Author: Sandeep Belgavi.

Run: python probe.py > measured_VERSION.json
"""
import json
import warnings

import numpy as np

T = np.dtypes.StringDType(na_object=np.nan)


def show(x):
    if isinstance(x, np.ndarray):
        return {"dtype": str(x.dtype).split("(")[0], "values": [show(v) for v in x.tolist()]}
    if isinstance(x, float):
        return "nan" if x != x else x
    return x.item() if isinstance(x, np.generic) else x


def attempt(fn):
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        try:
            r = {"result": show(fn())}
        except Exception as e:
            r = {"error": type(e).__name__, "message": str(e)[:120]}
    if seen:
        r["warning"] = sorted({w.category.__name__ for w in seen})
    return r


status = np.array(["open", "closed", np.nan, "open"], dtype=T)
twice = np.array(["open", np.nan, "open", np.nan], dtype=T)
flags = np.array(["yes", "", "(missing)"], dtype=np.dtypes.StringDType(na_object="(missing)"))
blank = np.array(["yes", "", ""], dtype=np.dtypes.StringDType(na_object=""))
A, B = 2**53, 2**53 + 1  # as float64 both are 9007199254740992.0
i8, u8 = np.int64, np.uint64

CASES = {
    "status != closed": lambda: status != "closed",
    "rows kept by status != closed": lambda: int((status != "closed").sum()),
    "rows kept by ~(status == closed)": lambda: int((~(status == "closed")).sum()),
    "rows kept, missing excluded explicitly": lambda: int((~np.isnan(status) & (status != "closed")).sum()),
    "object array != closed": lambda: np.array(["open", "closed", np.nan, "open"], dtype=object) != "closed",
    "unique with counts": lambda: [show(x) for x in np.unique(twice, return_counts=True)],
    "unique without counts": lambda: np.unique(twice),
    "text as bool, missing marker is text": lambda: flags.astype(bool),
    "text as bool, missing marker is empty": lambda: blank.astype(bool),
    "text as bool, no missing marker": lambda: np.array(["yes", "", ""], dtype=np.dtypes.StringDType()).astype(bool),
    "intersect1d int64 uint64 small": lambda: np.intersect1d(np.array([1, 2, 3], dtype=i8), np.array([2, 3, 4], dtype=u8)),
    "intersect1d int64 uint64, different ids": lambda: np.intersect1d(np.array([B], dtype=i8), np.array([A], dtype=u8)),
    "intersect1d int64 uint64, equal ids": lambda: np.intersect1d(np.array([B], dtype=i8), np.array([B], dtype=u8)),
    "digitize, falling large edges": lambda: np.digitize(np.array([B, A]), np.array([B, A])),
    "digitize, falling small edges": lambda: np.digitize(np.array([11, 10]), np.array([11, 10])),
    "insert, negative index out of bounds and a good one": lambda: np.insert(np.arange(3), [-5, 1], [70, 80]),
    "insert, only a negative index out of bounds": lambda: np.insert(np.arange(3), -5, 70),
    "nansum with NaT": lambda: str(np.nansum(np.array([1, "NaT", 2], dtype="timedelta64[s]"))),
    "nanmean with NaT": lambda: str(np.nanmean(np.array([1, "NaT", 3], dtype="timedelta64[s]"))),
    "concatenate 300 to uint8, axis None": lambda: np.concatenate((np.array([1, 2], dtype=np.uint8), 300), axis=None),
    "append 1 to uint8": lambda: np.append(np.array([1, 2], dtype=np.uint8), 1),
    "linspace inf inf": lambda: np.linspace(np.inf, np.inf, 3),
    "normal seed 7": lambda: np.random.default_rng(7).normal(size=3).round(6),
}


def poisson(lam, draws=20000):
    """A fingerprint of a long sample, so that two versions can be compared."""
    x = np.random.default_rng(7).poisson(lam, draws)
    return {"head": x[:5].tolist(), "sum": sum(x.tolist()), "variance_over_lam": round(float(x.var() / lam), 4)}


if __name__ == "__main__":
    out = {"numpy": np.__version__, "cases": {k: attempt(f) for k, f in CASES.items()},
           "poisson 20000 draws": {str(lam): poisson(lam) for lam in (3, 10, 50, 1000, 1e6, 1e9, 1e10, 1e11, 1e12, 1e15)}}
    print(json.dumps(out, indent=1))
