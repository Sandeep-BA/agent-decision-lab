"""Print the model's result for every preset and the recorded PostgreSQL 18.4 probe. Author: Sandeep Belgavi.
Run: python example.py"""
import json
from pathlib import Path
import model

HERE = Path(__file__).resolve().parent


def summary():
    return {'model': {k: model.preset(k)['metrics'] for k in model.PRESETS},
            'recorded': json.loads((HERE / 'recorded_pg18.4.json').read_text(encoding='utf-8'))}


if __name__ == '__main__':
    print(json.dumps(summary(), indent=1))
