"""Time ADK Python's internal $ref dereferencing on the doubling schema, one level per subprocess.

Author: Sandeep Belgavi. Original teaching example for aicassindra.com.

Calls google.adk.tools._gemini_schema_util._dereference_schema, the internal function that ADK uses
before it converts a tool's JSON Schema for Gemini. It is not a public API and may change; pin the
version you measure. Each level runs in its own process with a time limit, so a slow level cannot
stall the script. No model, network or credentials are used.

Usage: python adk_measure.py [max_levels] [seconds_per_level]
"""
import json
import subprocess
import sys
from importlib.metadata import version

CHILD = r"""
import json, sys, time
from expand import doubling_schema, nodes
from google.adk.tools._gemini_schema_util import _dereference_schema
s = doubling_schema(int(sys.argv[1]))
t = time.perf_counter()
try:
    out = _dereference_schema(s)
    print(json.dumps({"ok": True, "ms": round((time.perf_counter() - t) * 1000, 1), "nodes": nodes(out)}))
except Exception as e:
    print(json.dumps({"ok": False, "ms": round((time.perf_counter() - t) * 1000, 1), "error": type(e).__name__ + ": " + str(e)[:90]}))
"""


def main():
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    print(f"google-adk {version('google-adk')}, Python {sys.version.split()[0]}")
    for levels in range(8, top + 1):
        try:
            p = subprocess.run([sys.executable, "-c", CHILD, str(levels)], capture_output=True, text=True, timeout=limit)
            r = json.loads(p.stdout.strip().splitlines()[-1])
        except subprocess.TimeoutExpired:
            r = {"ok": False, "error": f"stopped after {limit:.0f} s"}
        detail = f"{r['ms']:>9} ms  {r['nodes']:>8} nodes" if r.get("ok") else f"{r.get('ms', ''):>9}{' ms' if 'ms' in r else '   '}  {r['error']}"
        print(f"  levels {levels:>2}: {detail}")


if __name__ == "__main__":
    main()
