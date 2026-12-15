"""Round-trip agent session events through PostgreSQL json and jsonb columns. Author: Sandeep Belgavi.

Each fixture is an event-shaped JSON document with the fields ADK Java 2.0 lists for workflows and
resumability (output, nodeInfo, isolationScope, actions.route, actions.agentState, actions.endOfAgent),
set to awkward values. The script stores each one in a `json` column and a `jsonb` column, reads the
text back and compares it with the original using a type-strict comparison: 3 and 3.0 differ, and an
empty list differs from null and from a missing key.

Connection settings come from the standard libpq variables (PGHOST, PGPORT, PGUSER, PGDATABASE).
Use a scratch database; the script creates and drops a temporary table only.
"""
from __future__ import annotations

import json
import sys

FIXTURES = {
    "route_empty_checkpoint_empty": '{"author": "approve", "output": {"refund": 12.50, "approved": true}, '
                                    '"nodeInfo": {"path": "wf@1/approve@1"}, "actions": {"route": [], "agentState": {}}}',
    "route_integer": '{"author": "classify", "nodeInfo": {"path": "wf@1/classify@1", "outputFor": ["wf@1"]}, "actions": {"route": [3]}}',
    "route_string_scope": '{"author": "refund_check", "isolationScope": "call-7", "actions": {"route": ["billing"], "endOfAgent": true}}',
    "route_absent": '{"author": "desk", "output": null, "actions": {}}',
    "numbers_as_written": '{"author": "quote", "output": {"a": 1e2, "tiny": 1.0E-7, "neg0": -0.0, "big": 12345678901234567890}}',
    "message_as_output": '{"author": "summary", "nodeInfo": {"path": "wf@1/sum@2", "messageAsOutput": true}, "output": "Refund approved for ORD-1001"}',
}


def strict_equal(a, b) -> bool:
    """Equal values with equal JSON types: int is not float, [] is not None, a missing key is not null."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(strict_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and a == 0.0:
        return str(a) == str(b)  # keep -0.0 distinct from 0.0
    return a == b


def differences(original: str, stored: str) -> list[str]:
    out = []
    if original != stored:
        out.append("text changed")
    if not strict_equal(json.loads(original), json.loads(stored)):
        out.append("parsed value changed")
    if list(json.loads(original)) != list(json.loads(stored)):
        out.append("top-level key order changed")
    return out


def run(conn) -> dict:
    report = {"server": conn.execute("show server_version").fetchone()[0], "fixtures": {}}
    conn.execute("create temporary table ev (id text primary key, j json, b jsonb)")
    for name, doc in FIXTURES.items():
        conn.execute("insert into ev values (%s, %s::json, %s::jsonb)", (name, doc, doc))
        j, b = conn.execute("select j::text, b::text from ev where id = %s", (name,)).fetchone()
        report["fixtures"][name] = {"json": differences(doc, j) or ["unchanged"], "jsonb": differences(doc, b) or ["unchanged"], "jsonb_text": b}
    conn.execute("create temporary table events (id int primary key, doc json not null, "
                 "doc_idx jsonb generated always as (doc::jsonb) stored)")
    conn.execute("create index on events using gin (doc_idx jsonb_path_ops)")
    conn.execute("insert into events (id, doc) values (1, %s)", (FIXTURES["route_integer"],))
    doc, = conn.execute("""select doc::text from events where doc_idx @> '{"actions": {"route": [3]}}'""").fetchone()
    report["generated_index_copy"] = {"found_by_jsonb_index": True, "restored_text_unchanged": doc == FIXTURES["route_integer"]}
    report["distinctions"] = {d: list(conn.execute("select %s::jsonb ? 'route', jsonb_typeof(%s::jsonb -> 'route')", (d, d)).fetchone())
                              for d in ('{"route": []}', '{"route": null}', "{}")}
    return report


def main() -> None:
    try:
        import psycopg
    except ImportError:
        sys.exit("pip install -r requirements.txt")
    with psycopg.connect(autocommit=True) as conn:
        print(json.dumps(run(conn), indent=1))


if __name__ == "__main__":
    main()
