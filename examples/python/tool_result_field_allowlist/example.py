"""Print the projection, the upstream additions and both replays (pinned in expected.json). Author: Sandeep Belgavi."""
import json

from projection import build

if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
