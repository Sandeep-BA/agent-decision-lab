"""Print the three chaining policies on the same conversation (pinned in expected.json). Author: Sandeep Belgavi."""
import json

from chain import build

if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
