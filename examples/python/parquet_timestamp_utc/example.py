"""Author: Sandeep Belgavi.

Parquet isAdjustedToUTC: what pyarrow writes, what pandas and DuckDB read back, and which calendar
day an order lands on under different session time zones. Writes three synthetic book orders
placed in Kolkata three ways (naive wall clock, instant with zone UTC, instant with zone
Asia/Kolkata), plus a file produced by a common mistake: instants converted to UTC digits with
the zone dropped. Includes the annotation check and business-day helper from the article.
"""
import datetime as dt
import importlib.metadata as md
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
KOLKATA = dt.timezone(dt.timedelta(hours=5, minutes=30))  # fixed +05:30; Kolkata has no daylight saving
WALL = [dt.datetime(2026, 11, 30, 23, 45), dt.datetime(2026, 12, 1, 0, 15), dt.datetime(2026, 12, 1, 9, 30)]
ORDER_IDS = [5101, 5102, 5103]
SESSIONS = ["UTC", "Asia/Kolkata", "America/New_York"]


def business_day(instant, zone):
    """The store's calendar day for an instant, computed in the store's zone."""
    return instant.astimezone(zone).date()


def check_timestamp_columns(path, instants, wall_clock):
    """Fail when a column's Parquet annotation contradicts what it is documented to mean."""
    import pyarrow.parquet as pq

    schema = pq.ParquetFile(path).metadata.schema
    problems = []
    for i in range(len(schema)):
        col = schema.column(i)
        text = str(col.logical_type)
        if not text.startswith("Timestamp("):
            continue
        adjusted = "isAdjustedToUTC=true" in text
        if col.name in instants and not adjusted:
            problems.append(f"{col.name}: documented as an instant but written without UTC adjustment")
        if col.name in wall_clock and adjusted:
            problems.append(f"{col.name}: documented as wall-clock but written as an instant")
    return problems


def write_files(folder):
    import pyarrow as pa
    import pyarrow.parquet as pq

    instants = [w.replace(tzinfo=KOLKATA) for w in WALL]
    orders = folder / "orders.parquet"
    pq.write_table(pa.table({
        "order_id": pa.array(ORDER_IDS),
        "placed_local": pa.array(WALL, pa.timestamp("us")),
        "placed_utc": pa.array(instants, pa.timestamp("us", tz="UTC")),
        "placed_kolkata": pa.array(instants, pa.timestamp("us", tz="Asia/Kolkata")),
    }), orders)
    naive = folder / "orders_naive_utc.parquet"
    utc_digits = [i.astimezone(dt.timezone.utc).replace(tzinfo=None) for i in instants]
    pq.write_table(pa.table({"order_id": pa.array(ORDER_IDS), "placed": pa.array(utc_digits, pa.timestamp("us"))}), naive)
    return orders, naive


def probe(folder):
    import duckdb
    import pyarrow.parquet as pq

    orders, naive = write_files(folder)
    meta = pq.ParquetFile(orders).metadata.schema
    out = {"versions": {p: md.version(p) for p in ("pyarrow", "pandas", "duckdb")}}
    out["utc_adjusted"] = {meta.column(i).name: "isAdjustedToUTC=true" in str(meta.column(i).logical_type)
                           for i in range(len(meta)) if str(meta.column(i).logical_type).startswith("Timestamp(")}
    out["arrow_types"] = {f.name: str(f.type) for f in pq.read_table(orders).schema}
    out["pandas_dtypes"] = {k: str(v) for k, v in pq.read_table(orders).to_pandas().dtypes.items()}
    out["check_documented_meaning"] = check_timestamp_columns(
        orders, instants={"placed_utc", "placed_kolkata"}, wall_clock={"placed_local"})
    out["check_naive_utc_file"] = check_timestamp_columns(naive, instants={"placed"}, wall_clock=set())
    days = {}
    for tz in SESSIONS:
        con = duckdb.connect()
        con.execute(f"SET TimeZone = '{tz}'")
        if tz == "UTC":
            out["duckdb_types"] = list(con.execute(
                "SELECT typeof(placed_local), typeof(placed_utc), typeof(placed_kolkata) FROM read_parquet(?) LIMIT 1",
                [orders.as_posix()]).fetchone())
        rows = con.execute("SELECT order_id, CAST(CAST(placed_local AS DATE) AS VARCHAR), CAST(CAST(placed_utc AS DATE) AS VARCHAR) "
                           "FROM read_parquet(?) ORDER BY order_id", [orders.as_posix()]).fetchall()
        days[tz] = {str(r[0]): {"placed_local": r[1], "placed_utc": r[2]} for r in rows}
        con.close()
    out["dates_by_session"] = days
    con = duckdb.connect()
    con.execute("SET TimeZone = 'Asia/Kolkata'")
    out["naive_utc_in_kolkata_session"] = {str(r[0]): [r[1], r[2]] for r in con.execute(
        "SELECT order_id, CAST(placed AS VARCHAR), CAST(CAST(placed AS DATE) AS VARCHAR) FROM read_parquet(?) ORDER BY 1",
        [naive.as_posix()]).fetchall()}
    con.close()
    out["business_day_kolkata"] = {str(o): business_day(w.replace(tzinfo=KOLKATA), KOLKATA).isoformat()
                                   for o, w in zip(ORDER_IDS, WALL)}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with tempfile.TemporaryDirectory() as d:
        out = probe(Path(d))
    text = json.dumps(out, indent=2) + "\n"
    if "--write" in argv:
        (HERE / "expected.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
