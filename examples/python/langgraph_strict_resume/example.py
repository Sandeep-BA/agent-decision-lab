"""Print the rule model's result for each preset. Author: Sandeep Belgavi. Run: python example.py"""
import json
import model


def summary():
    return {k: {'metrics': model.preset(k)['metrics'], 'outcomes': [r['outcome'] for r in model.preset(k)['rows']]} for k in model.PRESETS}


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
