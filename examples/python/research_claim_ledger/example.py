"""Print the status of every claim in the synthetic returns analysis (pinned in expected.json). Author: Sandeep Belgavi."""
import json

from ledger import build

if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
