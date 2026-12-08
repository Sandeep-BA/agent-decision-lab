"""Print the design comparison from the guide. Author: Sandeep Belgavi."""
import json

from batching import evaluate

DESIGNS = [
    ("retry_whole_by_position", 8, False),
    ("bisect", 8, False),
    ("per_item", 8, False),
    ("retry_whole_by_position", 1, False),
    ("bisect", 8, True),
]

if __name__ == "__main__":
    print(json.dumps([evaluate(d, s, pc) for d, s, pc in DESIGNS], indent=2))
