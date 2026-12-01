"""Calibration percentiles, derived caps and five cap policies on 600 synthetic requests. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json
import math  # noqa: F401  (used by some expressions)

import budget as m


def main():
    return m.report()


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
