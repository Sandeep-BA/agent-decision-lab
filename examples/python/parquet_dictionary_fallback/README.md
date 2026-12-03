# Parquet Dictionary Encoding Fallback Probe

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Parquet Dictionary Encoding Falls Back to Plain When the Dictionary Page Fills* (https://aicassindra.com/blogs/spark/parquet_dictionary_encoding_fallback.html).

`example.py` writes one synthetic ISBN-like string column of 1,000,000 rows at 1,000, 50,000 and 400,000 distinct values, each four ways (defaults, dictionary off, 16 MiB dictionary page limit, 100k-row groups), and reports file sizes, dictionary pages and the encodings list. `--report` runs the size-comparison check that flags a column likely to be falling back.

## Prerequisites

CPython 3.11 or newer and `pip install -r requirements.txt` (pyarrow 26.0.1). Writes temporary files to the system temp directory.

## Commands

From this directory:

```text
python -m venv .venv && .venv/Scripts/activate      # or: source .venv/bin/activate
pip install -r requirements.txt
python example.py                 # full probe, about a minute
python example.py --report 50000  # fallback check on 200,000 rows
python -m unittest -v test_example.py
```

## Expected output

`recorded-pyarrow-26.0.1.json`: at 50,000 distinct values the default file is 6,632,362 bytes, larger than with dictionaries off (6,537,237), and a 16 MiB limit shrinks it to 2,330,541. At 1,000 distinct values the default is 151,298 bytes against 2,468,697 without a dictionary. The encodings list is `PLAIN, RLE, RLE_DICTIONARY` in both healthy and fallen-back columns. `--report 50000` prints `suspect_fallback: true`.

## Limitations

One column, one value shape, Snappy compression, one pyarrow version. The 0.8 thresholds in the report are a heuristic for finding columns to inspect, not a rule from the Parquet format. Spark and other parquet-java writers use their own settings (`parquet.dictionary.page.size`). All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
