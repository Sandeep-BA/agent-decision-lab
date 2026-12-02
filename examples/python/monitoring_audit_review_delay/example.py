"""Every preset of the monitoring audit model, metrics only. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json

import model as m


def main():
    return {name: {'metrics': m.run_preset(name)['metrics']} for name in m.PRESETS}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
