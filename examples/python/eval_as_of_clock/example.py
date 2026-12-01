"""Wall-clock and pinned runs on four run dates, boundary runs and the off-by-one check. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json
import math  # noqa: F401  (used by some expressions)

import evalclock as m


def main():
    return json.loads(json.dumps(m.report()))


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
