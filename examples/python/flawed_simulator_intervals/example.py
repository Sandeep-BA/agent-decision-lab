"""The four worked interval scores from the paper (true k = 0.70) and every preset of the toy simulator. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json
import math  # noqa: F401  (used by some expressions)

import model as m


def main():
    return {'paper_rows': {f'{lo}-{hi}': round(m.interval_score(math.log10(lo), math.log10(hi), math.log10(0.70)), 3) for lo, hi in ((0.68, 0.72), (0.35, 1.40), (0.80, 1.75), (1.15, 1.25))}, 'presets': {name: m.run_preset(name)['metrics'] for name in m.PRESETS}}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
