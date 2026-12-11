# Author: Sandeep Belgavi. Find the nesting depth where Python's json module fails.
import json, sys, time
def nested(d, kind):
    return ("[" * d + "]" * d) if kind == "array" else ('{"a":' * d + "1" + "}" * d)
print(sys.version.split()[0], "recursionlimit", sys.getrecursionlimit())
for kind in ("array", "object"):
    for d in (100, 500, 900, 990, 1000, 1500, 5000, 100000, 1000000):
        s = nested(d, kind)
        t = time.perf_counter()
        try:
            json.loads(s); r = "ok"
        except RecursionError as e:
            r = "RecursionError"
        except Exception as e:
            r = type(e).__name__
        print(kind, d, len(s), r, round((time.perf_counter() - t) * 1000, 2), "ms")
# dumps of a deep structure built iteratively
x = []
for _ in range(5000): x = [x]
try: json.dumps(x); print("dumps 5000 ok")
except RecursionError: print("dumps 5000 RecursionError")
# pure-python decoder path
import json.decoder, json.scanner
dec = json.JSONDecoder(); dec.scan_once = json.scanner.py_make_scanner(dec)
for d in (500, 1000):
    try: dec.decode(nested(d, "array")); print("py scanner", d, "ok")
    except RecursionError: print("py scanner", d, "RecursionError")
