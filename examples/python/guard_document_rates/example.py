"""Print every preset of the chunked-guard model with its metrics. Author: Sandeep Belgavi.

Run: python example.py   (prints JSON matching expected.json)
"""
import json
import model

if __name__ == '__main__':
    print(json.dumps({name: model.run_preset(name)['metrics'] for name in model.PRESETS}, indent=1))
