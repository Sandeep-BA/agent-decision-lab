"""Print the tool name check (pinned in expected.json, produced on CPython 3.13). Author: Sandeep Belgavi."""
import json

from names import build

if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
