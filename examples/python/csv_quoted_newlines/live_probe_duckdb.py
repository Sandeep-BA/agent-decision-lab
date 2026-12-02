"""Optional: read the same file with DuckDB's CSV reader. Author: Sandeep Belgavi."""
import tempfile
from pathlib import Path

import duckdb

from csvsplit import generate

with tempfile.TemporaryDirectory() as tmp:
    path = (Path(tmp) / 'orders.csv').as_posix()
    generate(path)
    con = duckdb.connect()
    print('duckdb', duckdb.__version__)
    print('read_csv count:', con.execute(f"select count(*) from read_csv('{path}')").fetchone()[0])
    print('notes containing LF:', con.execute(f"select count(*) from read_csv('{path}') where note like '%' || chr(10) || '%'").fetchone()[0])
    print('read_csv parallel=false count:', con.execute(f"select count(*) from read_csv('{path}', parallel=false)").fetchone()[0])
    con.close()
