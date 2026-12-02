"""Audit the deployment before and after the fixes. Author: Sandeep Belgavi."""
import json
from pathlib import Path

from audit import audit

HERE = Path(__file__).parent


def main():
    return {name: audit(json.loads((HERE / 'fixtures' / f'{name}.json').read_text(encoding='utf-8')))
            for name in ('before_upgrade', 'after_fixes')}


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
