"""Author: Sandeep Belgavi. Assert the behaviours the article relies on, for any run.py result file.
Usage: python check_result.py result.json   (exit 0 when every claim holds)"""
import json, sys

r = json.load(open(sys.argv[1], encoding="utf-8"))
for comp in ("pglz", "lz4"):
    x = r[comp]
    assert x["rows"] == 2000
    assert x["toast_bytes"] > 100 * x["heap_bytes"], "the documents live in the TOAST table, not the heap"
    assert x["buffers_jsonb_key"] > 100 * x["buffers_plain_column"], "one key reads the whole TOASTed value"
    assert x["toast_bytes_after_one_key_update"] >= 1.9 * x["toast_bytes"], "a one-key update writes a new copy"
    assert x["toast_bytes_after_plain_column_update"] == x["toast_bytes_after_one_key_update"], "a plain-column update reuses the TOAST pointer"
assert r["lz4"]["compression"] == "lz4" and r["lz4"]["avg_stored_value_bytes"] < r["lz4"]["avg_text_length_bytes"]
print(json.dumps({"checked": sys.argv[1], "version": r["version"], "ok": True}))
