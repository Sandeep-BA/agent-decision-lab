"""Compare the loop with and without reset. Author: Sandeep Belgavi."""
import json
from loop import run

RESULT = {"reset": run(True), "no_reset": run(False)}

if __name__ == "__main__":
    print(json.dumps(RESULT, indent=2))
