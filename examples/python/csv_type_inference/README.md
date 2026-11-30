# pandas read_csv Guesses Types: Leading Zeros, NA Strings and Long IDs Change on Load

Author: **Sandeep Belgavi**.

Original teaching example, companion to *pandas read_csv Guesses Types: Leading Zeros, NA Strings and Long IDs Change on Load* (https://aicassindra.com/blogs/spark/pandas_read_csv_type_inference_identifiers.html).

`contract.py` scans raw CSV text, with the standard library, for values that `pandas.read_csv` type inference changes: leading zeros, default missing-value strings and integers above 2**53 in a column with blanks. It emits explicit `read_csv` arguments. `probe_pandas.py` records what pandas 3.1.1 does with defaults and with the contract.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install for `example.py` and the tests. The tests marked WithPandas and the probe need `pip install -r requirements-probe.txt` (pandas 3.1.1).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: `isbn` and `customer_code` flagged for leading zeros, `region` for `NA, null`, `ref` for `N/A, null`, `parent_order_id` for two large integers with a blank; the contract sets `keep_default_na=False` and blanks as missing only in `qty` and `parent_order_id`. `recorded-pandas-3.1.1.txt`: defaults drop the zeros, turn the NA strings into missing values and make a long id with a blank float64 (9007199254740993 becomes 9007199254740992.0).

## Limitations

The scanner flags risks; it does not know which columns are identifiers. Other engines and read_excel need their own checks. All data is synthetic. Views are my own and do not represent any employer, past or present.
