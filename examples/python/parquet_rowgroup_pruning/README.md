# Cluster Parquet Rows to Make Min-Max Filtering More Selective

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Cluster Parquet Rows to Make Min-Max Filtering More Selective* (https://aicassindra.com/blogs/databases/parquet_row_group_stats_clustering.html).

`example.py` writes the same synthetic order lines to Parquet twice (sorted by `customer_id` and in random order, 50,000 rows per row group, zstd) and reads each with a filter through a file object that counts every byte requested. It reports which row groups' statistics overlap the filter (a calculation) and the bytes read (a measurement).

## Prerequisites

CPython 3.11 or newer and `pip install -r requirements.txt` (pyarrow 26.0.1).

## Commands

From this directory:

```text
python example.py            # 1,000,000 rows
python example.py 200000     # quicker
python -m unittest -v test_example.py
```

## Expected output

`expected-1m-pyarrow-26.0.1.json`: for customers 50,000 to 50,999 the sorted file read 505,634 bytes and the shuffled file 8,002,493 bytes for the same 5,093 rows.

## Limitations

One synthetic column distribution and one reader. Other engines use statistics differently; measure with your engine's own metrics too. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

The accompanying `.env.example` documents optional settings. Offline tests need no secrets.
