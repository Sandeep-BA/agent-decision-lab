"""Every preset of the scheduled-job jitter model, metrics and per-hour rows. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json

import model


def main():
    out = {}
    for name in model.PRESETS:
        r = model.run_preset(name)
        out[name] = {'metrics': r['metrics'], 'rows': r['rows']}
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
