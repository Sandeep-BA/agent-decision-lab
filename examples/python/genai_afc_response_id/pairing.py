"""Pair function responses with calls by id. Author: Sandeep Belgavi."""


def pair_by_id(calls, results_by_id):
    """calls: list of (id, name); returns list of dicts ready for FunctionResponse(name, response, id)."""
    out = []
    for call_id, name in calls:
        if call_id is None:
            raise ValueError("function call without an id")
        out.append({"name": name, "id": call_id, "response": results_by_id[call_id]})
    return out
