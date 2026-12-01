"""Six scripted orders under the three undo policies. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json
import math  # noqa: F401  (used by some expressions)

import saga as m


def main():
    return {name: m.run_policy(name) for name in m.POLICIES}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
