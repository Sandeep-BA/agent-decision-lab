"""Predict what a failed pgjdbc batch leaves committed. Author: Sandeep Belgavi.

Model of two rules read in pgjdbc 42.7.15 (QueryExecutorImpl) and checked with BatchProbe.java:
- Each statement that returns no rows is estimated at 250 bytes of response. Before sending a
  statement that would bring the estimate to 64,000 bytes, the driver sends a Sync. With auto-commit
  on, each segment between Syncs is one implicit transaction.
- With reWriteBatchedInserts=true, n rows were sent as multi-row INSERTs following the binary
  decomposition of n (1,000 = 512 + 256 + 128 + 64 + 32 + 8 in the probe).
The constants are driver internals and may change; this model is for understanding, not for logic.
"""
from __future__ import annotations

import json

NODATA_QUERY_RESPONSE_SIZE_BYTES = 250
MAX_BUFFERED_RECV_BYTES = 64000
EXECUTE_FAILED, SUCCESS_NO_INFO = -3, -2


def rewrite_chunks(rows: int) -> list[int]:
    return [1 << b for b in range(rows.bit_length() - 1, -1, -1) if rows & (1 << b)]


def segments(statements: int, per_statement: int = NODATA_QUERY_RESPONSE_SIZE_BYTES) -> list[range]:
    """Split statement indexes into Sync segments the way flushIfDeadlockRisk does."""
    out, start, est = [], 0, per_statement
    for i in range(1, statements):
        if est + per_statement < MAX_BUFFERED_RECV_BYTES:
            est += per_statement
        else:
            out.append(range(start, i))
            start, est = i, per_statement
    out.append(range(start, statements))
    return out


def predict(rows: int, failing_row: int | None, rewrite: bool, autocommit: bool) -> dict:
    """failing_row is zero-based. Returns rows left in the table and the update-count summary."""
    sizes = rewrite_chunks(rows) if rewrite else [1] * rows
    starts = [sum(sizes[:k]) for k in range(len(sizes))]
    ok = SUCCESS_NO_INFO if rewrite else 1
    if failing_row is None:
        return {"rows_committed": rows, "counts": {str(ok): rows}, "statements": len(sizes),
                "error_names_entry": None}
    failing_stmt = max(k for k, s in enumerate(starts) if s <= failing_row)
    segs = segments(len(sizes))
    failing_seg = next(i for i, sg in enumerate(segs) if failing_stmt in sg)
    committed_stmts = sum(len(sg) for sg in segs[:failing_seg]) if autocommit else 0
    committed_rows = sum(sizes[:committed_stmts])
    counts = {str(ok): committed_rows, str(EXECUTE_FAILED): rows - committed_rows}
    return {"rows_committed": committed_rows, "counts": {k: v for k, v in counts.items() if v},
            "statements": len(sizes), "error_names_entry": failing_stmt}


def demo() -> list[dict]:
    out = []
    for rewrite in (False, True):
        for autocommit, failing in ((False, None), (False, 499), (True, 499)):
            out.append({"rewrite": rewrite, "autocommit": autocommit, "failing_row": failing,
                        **predict(1000, failing, rewrite, autocommit)})
    return out


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
