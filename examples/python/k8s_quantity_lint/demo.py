"""Lint the synthetic manifests, or paths given on the command line. Author: Sandeep Belgavi.

Exit status is 1 when any error is found, so it can gate a pull request.
"""
import json, sys
from pathlib import Path
from lint import lint_paths

HERE = Path(__file__).parent
FIXTURES = sorted((HERE / "manifests").iterdir())
FINDINGS = [{"severity": s, "rule": r, "at": a, "detail": d} for s, r, a, d in lint_paths(FIXTURES)]

if __name__ == "__main__":
    findings = FINDINGS if len(sys.argv) == 1 else [{"severity": s, "rule": r, "at": a, "detail": d} for s, r, a, d in lint_paths(sys.argv[1:])]
    print(json.dumps(findings, indent=2))
    sys.exit(1 if any(f["severity"] == "error" for f in findings) else 0)
