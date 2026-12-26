"""Write one synthetic table with each data page version and report what is in the file. Author: Sandeep Belgavi.

The first byte group of a page header names the page type; the footer does not.
"""
import hashlib
import json
import random
import sys
import tempfile
from pathlib import Path

ROWS = 200_000
PAGE_TYPES = {0: "DATA_PAGE", 2: "DICTIONARY_PAGE", 3: "DATA_PAGE_V2"}
WORDS = ["refund", "replacement", "late", "damaged", "pages", "missing", "supplier", "cover", "order", "return"]


def page_type(data, offset):
    """Read the type field of the Thrift compact page header at this offset."""
    if data[offset] != 0x15:
        raise ValueError("no page header at this offset")
    value = shift = 0
    while True:
        offset += 1
        value |= (data[offset] & 127) << shift
        shift += 7
        if data[offset] < 128:
            return PAGE_TYPES[(value >> 1) ^ -(value & 1)]


def first_page_types(path):
    """Type of the first data page of every column in every row group."""
    import pyarrow.parquet as pq

    data, meta = Path(path).read_bytes(), pq.read_metadata(path)
    return {(g, meta.row_group(g).column(i).path_in_schema): page_type(data, meta.row_group(g).column(i).data_page_offset)
            for g in range(meta.num_row_groups) for i in range(meta.num_columns)}


def table(rows=ROWS):
    import pyarrow as pa

    r = random.Random(27)
    return pa.table({
        "case_id": pa.array([f"CASE-{i:07d}" for i in range(rows)]),
        "status": pa.array([r.choice(["open", "closed", "refunded"]) for _ in range(rows)]),
        "approved_by": pa.array([r.choice(["Geetha", "Jenya", "Tanishka"]) if r.random() < .1 else None for _ in range(rows)]),
        "amount": pa.array([r.randrange(1, 10**9) / 7 for _ in range(rows)]),
        "digest": pa.array([hashlib.sha256(str(i).encode()).digest() for i in range(rows)], pa.binary(32)),
        "note": pa.array([" ".join(r.choices(WORDS, k=8)) for _ in range(rows)]),
        "tags": pa.array([r.choices(WORDS, k=r.randrange(0, 4)) for _ in range(rows)], pa.list_(pa.string())),
    })


def measure(rows=ROWS):
    import pyarrow as pa
    import pyarrow.parquet as pq

    t, out = table(rows), {"pyarrow": pa.__version__, "rows": rows, "files": {}}
    with tempfile.TemporaryDirectory() as d:
        for compression in ("snappy", "zstd", "none"):
            for name, options in (("default", {}), ("v1", {"data_page_version": "1.0"}), ("v2", {"data_page_version": "2.0"})):
                path = str(Path(d) / f"{compression}_{name}.parquet")
                pq.write_table(t, path, compression=compression, **options)
                meta = pq.read_metadata(path)
                group = meta.row_group(0)
                out["files"][f"{compression} {name}"] = {
                    "size": Path(path).stat().st_size,
                    "pages": sorted(set(first_page_types(path).values())),
                    "format_version": meta.format_version,
                    "reads_back_equal": pq.read_table(path).equals(t),
                    "columns": {group.column(i).path_in_schema: group.column(i).total_compressed_size for i in range(meta.num_columns)},
                }
    return out


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "inspect":
        for key, kind in first_page_types(sys.argv[2]).items():
            print(*key, kind)
        return
    out = measure()
    if len(sys.argv) == 2:
        Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("pyarrow", out["pyarrow"])
    for name, f in out["files"].items():
        print(f"{name:15}{f['size']:>12,} {','.join(f['pages'])} format {f['format_version']} equal {f['reads_back_equal']}")


if __name__ == "__main__":
    main()
