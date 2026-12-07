"""Scan the synthetic policies, or manifest paths given on the command line. Author: Sandeep Belgavi."""
import json, sys
from pathlib import Path
from scan import scan_paths

FIXTURES = sorted((Path(__file__).parent / "policies").iterdir())
FINDINGS = scan_paths(FIXTURES)

if __name__ == "__main__":
    print(json.dumps(FINDINGS if len(sys.argv) == 1 else scan_paths(sys.argv[1:]), indent=2))
