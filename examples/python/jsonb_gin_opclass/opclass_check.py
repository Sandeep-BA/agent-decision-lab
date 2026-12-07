"""Which query shapes can each jsonb GIN operator class serve? Author: Sandeep Belgavi.

Builds two small synthetic tables of Belgavi's Book Store help-desk cases, one
indexed with jsonb_ops and one with jsonb_path_ops, plus an expression B-tree,
and asks EXPLAIN which index each query shape uses. Sequential scans are
disabled for the check so the answer is "can this index serve the operator",
not "did the planner prefer it on this data". Needs psycopg (see requirements.txt) for live runs.
"""
import json

QUERIES = {
    "containment status": """doc @> '{"status":"escalated"}'""",
    "containment array element": """doc @> '{"tags":["damaged"]}'""",
    "jsonpath exists": """doc @? '$.tags[*] ? (@ == "damaged")'""",
    "jsonpath predicate": """doc @@ '$.status == "escalated"'""",
    "key exists": "doc ? 'priority'",
    "text extraction equality": "doc->>'status' = 'escalated'",
}

SETUP = """
drop table if exists opc_ops, opc_path;
create table opc_ops (id bigint generated always as identity, doc jsonb not null);
insert into opc_ops (doc)
select jsonb_build_object('case', 'CASE-' || (100000 + g),
  'status', (array['open','waiting','escalated','resolved','closed'])[1 + (g * 7) % 5],
  'tags', case when g % 50 = 0 then '["damaged","return"]'::jsonb else '[]'::jsonb end)
  || case when g % 200 = 0 then '{"priority":"high"}'::jsonb else '{}'::jsonb end
from generate_series(1, 20000) g;
create table opc_path (like opc_ops including all);
insert into opc_path (doc) select doc from opc_ops;
create index opc_ops_gin on opc_ops using gin (doc jsonb_ops);
create index opc_path_gin on opc_path using gin (doc jsonb_path_ops);
create index opc_path_status on opc_path ((doc->>'status'));
analyze opc_ops; analyze opc_path;
"""


def _connect(dsn):
    import psycopg  # imported lazily so the recorded tests need no dependency
    return psycopg.connect(dsn, autocommit=True)


def indexes_used(plan):
    found, stack = [], [plan[0]["Plan"]]
    while stack:
        node = stack.pop()
        if "Index Name" in node:
            found.append(node["Index Name"])
        stack.extend(node.get("Plans", []))
    return sorted(found)


def check_live(dsn):
    result = {}
    with _connect(dsn) as conn:
        conn.execute(SETUP)
        conn.execute("set enable_seqscan = off")
        for label, where in QUERIES.items():
            row = {}
            for table in ("opc_ops", "opc_path"):
                plan = conn.execute(f"explain (format json) select count(*) from {table} where {where}").fetchone()[0]
                row[table] = indexes_used(plan)
            result[label] = row
        conn.execute("drop table opc_ops, opc_path")
    return result


def summarize(result):
    """Reduce to which operator class serves each query shape."""
    return {label: {"jsonb_ops": "opc_ops_gin" in row["opc_ops"], "jsonb_path_ops": "opc_path_gin" in row["opc_path"],
                    "expression_btree": "opc_path_status" in row["opc_path"]} for label, row in result.items()}
