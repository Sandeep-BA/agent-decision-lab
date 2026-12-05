"""Compare drop-on-full and blocking enqueue on a virtual clock. Author: Sandeep Belgavi."""
import json
from wiretap import simulate

if __name__ == "__main__":
    print(json.dumps([simulate("drop"), simulate("block")], indent=1))
