"""Print the pooled-session model results (pinned in expected.json). Author: Sandeep Belgavi."""
import json

from pool_model import build

if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
