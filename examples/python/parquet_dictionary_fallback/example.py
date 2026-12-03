"""Measure Parquet dictionary-encoding fallback with pyarrow and flag columns that are falling back.

Author: Sandeep Belgavi. Original teaching example. Writes one synthetic ISBN-like string column at several
cardinalities four ways (defaults, dictionary off, a 16 MiB dictionary page limit, 100k-row groups) and
reports file sizes and dictionary pages. The column-chunk encodings list reports PLAIN whether or not a
fallback happened (the dictionary page itself is PLAIN), so detection compares sizes instead.
"""
import argparse
import json
import os
import sys
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq


def column(rows, distinct):
    return pa.array([f"ISBN-{(i * 7919) % distinct:013d}" for i in range(rows)])


def write(table, **options):
    path = os.path.join(tempfile.gettempdir(), "dict_fallback_example.parquet")
    pq.write_table(table, path, **options)
    md = pq.ParquetFile(path).metadata
    chunks = [md.row_group(i).column(0) for i in range(md.num_row_groups)]
    first = chunks[0]
    return {"file_bytes": os.path.getsize(path), "row_groups": md.num_row_groups,
            "column_bytes": sum(c.total_compressed_size for c in chunks),
            "dictionary_pages": sum(c.has_dictionary_page for c in chunks),
            "first_dict_page_bytes": (first.data_page_offset - first.dictionary_page_offset) if first.has_dictionary_page else 0,
            "encodings": sorted({e for c in chunks for e in c.encodings})}


def dictionary_report(values, threshold=0.8):
    """Flag a column whose default size is close to no-dictionary while a larger limit shrinks it."""
    t = pa.table({"v": pa.array(values)})
    on = write(t)["column_bytes"]
    off = write(t, use_dictionary=False)["column_bytes"]
    big = write(t, dictionary_pagesize_limit=16 * 1024 * 1024)["column_bytes"]
    return {"default": on, "no_dictionary": off, "16MiB_limit": big,
            "suspect_fallback": on > threshold * off and big < threshold * on}


def probe(rows, cardinalities):
    out = {"pyarrow": pa.__version__, "rows": rows, "cases": {}}
    for distinct in cardinalities:
        t = pa.table({"isbn": column(rows, distinct)})
        out["cases"][str(distinct)] = {
            "default": write(t),
            "dictionary_off": write(t, use_dictionary=False),
            "limit_16MiB": write(t, dictionary_pagesize_limit=16 * 1024 * 1024),
            "row_groups_100k": write(t, row_group_size=100_000),
        }
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rows", type=int, default=1_000_000)
    ap.add_argument("--distinct", type=int, nargs="+", default=[1_000, 50_000, 400_000])
    ap.add_argument("--report", type=int, metavar="DISTINCT", help="run only the fallback check on 200,000 rows")
    a = ap.parse_args(argv)
    if a.report:
        print(json.dumps(dictionary_report([f"ISBN-{(i * 7919) % a.report:013d}" for i in range(200_000)])))
        return 0
    print(json.dumps(probe(a.rows, a.distinct), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
