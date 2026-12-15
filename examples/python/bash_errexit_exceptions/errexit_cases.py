"""Where Bash set -e stops a script and where it does not. Author: Sandeep Belgavi.

Runs each case in a fresh `bash -c` and records the exit status and the output. A case "continued"
when the line after the failure ran (it prints `reached`, `after-false` or `after-local`).
Needs Bash on PATH (Linux, macOS with a current Bash, or Git Bash on Windows). No network.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess

CASES = [
    ("pipeline_without_pipefail", "set -e; false | true; echo reached"),
    ("pipeline_with_pipefail", "set -eo pipefail; false | true; echo reached"),
    ("function_called_plainly", "set -e; f() { false; echo after-false; }; f; echo reached"),
    ("function_called_in_if", "set -e; f() { false; echo after-false; }; if f; then echo f-ok; fi; echo reached"),
    ("function_left_of_or_list", "set -e; f() { false; echo after-false; }; f || echo f-failed; echo reached"),
    ("command_substitution", 'set -e; x=$(false; echo sub-continued); echo "x=$x"; echo reached'),
    ("substitution_inherit_errexit", 'set -e; shopt -s inherit_errexit; x=$(false; echo sub-continued); echo "x=$x"; echo reached'),
    ("local_with_assignment", "set -e; g() { local x=$(false); echo after-local; }; g; echo reached"),
    ("local_then_assignment", "set -e; g() { local x; x=$(false); echo after-local; }; g; echo reached"),
    ("substitution_inside_echo", 'set -e; echo "value=$(false)"; echo reached'),
    ("post_increment_from_zero", 'set -e; count=0; ((count++)); echo "count=$count"; echo reached'),
    ("arithmetic_assignment", 'set -e; count=0; count=$((count+1)); echo "count=$count"; echo reached'),
    ("and_list_last_in_function", "set -e; h() { [ -f /nonexistent ] && echo found; }; h; echo reached"),
    ("and_list_at_top_level", "set -e; [ -f /nonexistent ] && echo found; echo reached"),
    ("negated_command", "set -e; ! true; echo reached"),
    ("err_trap_in_function_without_E", 'set -e; trap "echo trap-fired" ERR; f() { false; }; f; echo reached'),
    ("err_trap_in_function_with_E", 'set -eE; trap "echo trap-fired" ERR; f() { false; }; f; echo reached'),
]

STRICT_HEADER = """set -Eeuo pipefail
shopt -s inherit_errexit
trap 'echo "failed at line $LINENO: $BASH_COMMAND" >&2' ERR
n=0; ((n += 1)); echo "n=$n"
export_refunds() { false; echo "should not print"; }
export_refunds
echo "should not reach"
"""


def bash() -> str | None:
    return shutil.which("bash")


def run(body: str) -> dict:
    p = subprocess.run([bash(), "-c", body], capture_output=True, text=True, timeout=30)
    out = [l for l in (p.stdout + p.stderr).splitlines() if l]
    return {"exit": p.returncode, "output": out,
            "continued": any(l in ("reached", "after-false", "after-local") for l in out)}


def run_all() -> dict:
    version = subprocess.run([bash(), "-c", "echo $BASH_VERSION"], capture_output=True, text=True).stdout.strip()
    rows = {name: run(body) for name, body in CASES}
    rows["strict_header"] = run(STRICT_HEADER)
    return {"bash": version, "cases": rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not bash():
        raise SystemExit("bash not found on PATH")
    res = run_all()
    if a.json:
        print(json.dumps(res, indent=1))
        return
    print("bash", res["bash"])
    for name, r in res["cases"].items():
        print(f"{name:32} exit={r['exit']:<3} continued={str(r['continued']):5} output={' | '.join(r['output'])}")


if __name__ == "__main__":
    main()
