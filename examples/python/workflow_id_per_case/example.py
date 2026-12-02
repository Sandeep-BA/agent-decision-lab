"""Replay the fixture under every strategy and print the metrics. Author: Sandeep Belgavi.

Run: python example.py            (prints JSON; compare with expected.json)
"""
import json

import model


def main():
    return {name: model.run(name)['metrics'] for name in model.STRATEGIES}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
