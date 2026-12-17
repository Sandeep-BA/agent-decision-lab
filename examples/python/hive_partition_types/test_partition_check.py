"""Expected-outcome tests. Author: Sandeep Belgavi. Run: python -m unittest -v
The DuckDB tests run only when duckdb 2.0.1 is installed (requirements.txt); the validator tests need nothing."""
import shutil, tempfile, unittest
from pathlib import Path
import partition_check as pc

try:
    import duckdb
except ImportError:  # validator tests still run
    duckdb = None


class Validator(unittest.TestCase):
    def test_flags_non_conforming_directories(self):
        bad = pc.bad_partitions(pc.LAYOUT)
        self.assertEqual([(k, v) for _, k, v in bad], [('store', '7'), ('store', '10'), ('store', 'K12'), ('day', '2026-12-2')])

    def test_sql_pins_types(self):
        self.assertIn("hive_types = {'store': VARCHAR, 'day': DATE}", pc.pinned_view_sql('x/**/*.parquet', {'store': 'VARCHAR', 'day': 'DATE'}))
        with self.assertRaises(ValueError):
            pc.pinned_view_sql('x', {})


@unittest.skipIf(duckdb is None or getattr(duckdb, '__version__', '') != '2.0.1', 'needs duckdb 2.0.1')
class DuckDBBehaviour(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write(self, store):
        p = self.root / f'store={store}'
        p.mkdir(parents=True)
        duckdb.connect().execute(f"COPY (SELECT 1 AS order_id) TO '{(p / 'part-0.parquet').as_posix()}' (FORMAT parquet)")

    def read(self, extra='', where=''):
        g = self.root.as_posix() + '/**/*.parquet'
        rel = duckdb.connect().sql(f"SELECT store FROM read_parquet('{g}', hive_partitioning = true{extra}) {where} ORDER BY ALL")
        return str(rel.types[0]), [r[0] for r in rel.fetchall()]

    def test_type_flips_when_a_padded_code_appears(self):
        self.write('7'); self.write('10')
        self.assertEqual(self.read()[0], 'BIGINT')
        self.write('007')
        self.assertEqual(self.read(), ('VARCHAR', ['007', '10', '7']))

    def test_integer_filter_merges_codes(self):
        self.write('007'); self.write('7'); self.write('010')
        self.assertEqual(len(self.read(where='WHERE store = 7')[1]), 2)
        self.assertEqual(self.read(where="WHERE store = '007'")[1], ['007'])

    def test_pinned_varchar_is_stable(self):
        self.write('7'); self.write('10')
        self.assertEqual(self.read(", hive_types = {'store': VARCHAR}"), ('VARCHAR', ['10', '7']))


if __name__ == '__main__':
    unittest.main()
