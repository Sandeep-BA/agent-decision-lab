"""Reject JSON documents nested deeper than a limit before parsing them. Author: Sandeep Belgavi.
Iterative, so it cannot itself hit a recursion limit; it skips brackets inside strings."""
import json

class TooDeep(ValueError):
    pass

def max_depth(text: str, limit: int | None = None) -> int:
    depth = deepest = 0
    in_string = escaped = False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch in "[{":
            depth += 1
            if depth > deepest:
                deepest = depth
                if limit is not None and depth > limit:
                    raise TooDeep(f"nesting depth {depth} exceeds {limit}")
        elif ch in "]}":
            depth -= 1
    return deepest

def loads_bounded(text: str, limit: int = 64):
    """Parse with a depth limit. A malformed document still fails in json.loads afterwards."""
    max_depth(text, limit)
    return json.loads(text)

def jsonrpc_error_for(body: str, limit: int = 64):
    """What a JSON-RPC server should answer: -32700 Parse error for unparseable or too-deep bodies."""
    try:
        loads_bounded(body, limit)
        return None
    except (TooDeep, ValueError, RecursionError) as e:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error", "data": type(e).__name__}}

if __name__ == "__main__":
    out = {d: max_depth("[" * d + "]" * d) for d in (1, 64, 3000)}
    out["string_brackets"] = max_depth('{"note": "[[[[[[ not nesting"}')
    out["rpc_deep"] = jsonrpc_error_for('{"jsonrpc":"2.0","method":"message/send","params":' + "[" * 100 + "]" * 100 + ',"id":1}')
    print(json.dumps(out, indent=1))
