# duckdb_csv_sample

**Author: Sandeep Belgavi**

Companion to the guide *DuckDB CSV Detection Samples Rows: Values Past the Sample* on aicassindra.com
(https://aicassindra.com/blogs/databases/duckdb_csv_sniffer_sample_size.html).

`sniff.py` writes synthetic 50,000-row book-order exports for Belgavi's Book Store, each with one odd value in the `store_ref` column at a chosen row, and loads them with DuckDB `read_csv` under several options: the defaults, `sample_size = -1`, `ignore_errors`, declared `types`, and `store_rejects`, and loads the late file into a table with and without declared columns.

Files: sniff.py, test_sniff.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer with duckdb 2.0.1; recorded with Python 3.13 on Windows 11. The CSV files go to a temporary folder that is removed at the end.

## Run

```
python -m pip install -r requirements.txt
python sniff.py
python -m unittest -v
```

## Expected output

```
duckdb 2.0.1
text at row 50000, defaults                                {'error': 'ConversionException', 'message': 'Conversion Error: CSV Error on Line: 50001'}
text at row 1000, defaults                                 {'type': 'VARCHAR', 'rows': 50000, 'rows_30000_50000': ['70000', '90000']}
text at row 50000, sample_size = -1                        {'type': 'VARCHAR', 'rows': 50000, 'rows_30000_50000': ['70000', 'B-1007']}
text at row 50000, ignore_errors = true                    {'type': 'BIGINT', 'rows': 50000, 'rows_30000_50000': [70000]}
text at row 50000, types = {'store_ref': 'VARCHAR'}        {'type': 'VARCHAR', 'rows': 50000, 'rows_30000_50000': ['70000', 'B-1007']}
leading zeros at row 30000, defaults                       {'type': 'BIGINT', 'rows': 50000, 'rows_30000_50000': [70031, 90000]}
leading zeros at row 30000, types = {'store_ref': 'VARCHAR'} {'type': 'VARCHAR', 'rows': 50000, 'rows_30000_50000': ['0070031', '90000']}
ignore_errors, rows seen by query shape: {'count(*)': 50000, 'count(store_ref)': 49999, 'order 50000, reading order_id': 1, 'order 50000, reading order_id and store_ref': 0}
store_rejects, by query shape: {'count(*)': {'rows': 50000, 'rejects': []}, 'count(store_ref)': {'rows': 49999, 'rejects': [(50001, 'store_ref', 'CAST')]}}
table load, detected types: {'rows': 49999, 'rejected': 1} declared columns: {'rows': 50000, 'rejected': 0}
```

## Tests

Seven tests: the late text value failing the load, the early one being sampled, `sample_size = -1` and declared types keeping the value, leading zeros lost under BIGINT without an error, `ignore_errors` depending on the columns a query reads, `store_rejects` recording the skipped row, and the table load with and without declared columns.

## Limitations

- DuckDB 2.0.1 with its default sample settings; another version can sample differently.
- One odd value per file. Real exports have several, and dates, decimals and quoting have their own detection rules.
