"""Compare four compaction strategies against the store. Author: Sandeep Belgavi."""
import json

import history

if __name__ == '__main__':
    print(json.dumps(history.run(), indent=2))
