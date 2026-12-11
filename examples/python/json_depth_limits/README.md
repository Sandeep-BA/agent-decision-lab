# json_depth_limits

**Author: Sandeep Belgavi**

Companion to the guide *Set a JSON Nesting Depth Limit Before the Parser Does It for You* on aicassindra.com
(https://aicassindra.com/blogs/security/json_nesting_depth_limits.html).

`depth_guard.py` counts bracket depth without parsing, skipping strings and escapes, and returns a JSON-RPC parse error when a limit is exceeded. Probes record what Python, Node.js and Jackson do by default.

Files: depth_guard.py, test_depth_guard.py, expected_output.json, probe_python.py, probe_node.js, DepthProbe.java, probe_*_output.txt.

## Prerequisites

Python 3.11 or newer for the guard and tests (standard library only). Optional probes: Node.js 22, JDK 17 or newer with jackson-core 2.21.1 or 2.23.0 from Maven Central.

## Run

```
python depth_guard.py
python -m unittest -v
python probe_python.py
node probe_node.js
# javac -cp jackson-core-2.23.0.jar DepthProbe.java && java -cp jackson-core-2.23.0.jar:. DepthProbe
```

## Expected results

On CPython 3.13.5 json.loads accepted 2,998 levels and raised RecursionError at 2,999. Node.js 22.17.0 parsed 5,000,000 levels. Jackson 2.21.1 and 2.23.0 stopped at 1,001 levels with StreamConstraintsException. The guard returns error -32700 for a 3,000-level body with a limit of 64.

## Tests

The tests check depth counting, brackets inside strings, rejection before parsing, a depth the parser cannot handle, and the JSON-RPC error shape.

## Limitations

- Parser limits depend on version and build; rerun the probes on your own runtime.
- The guard counts depth only; size limits are separate.
