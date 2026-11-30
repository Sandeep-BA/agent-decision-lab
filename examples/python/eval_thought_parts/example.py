"""Re-score five stored responses with and without thought parts. Author: Sandeep Belgavi."""
import json
from pathlib import Path
import rebaseline as R

if __name__ == '__main__':
    cases = json.loads(Path(__file__).with_name('fixtures.json').read_text(encoding='utf-8'))
    print(json.dumps(R.rebaseline(cases), indent=2))
