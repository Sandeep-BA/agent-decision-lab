"""Print the scan report and the load contract for the sample export (pinned in expected.json). Author: Sandeep Belgavi."""
import json

from contract import build

if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
