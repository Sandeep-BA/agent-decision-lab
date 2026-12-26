# parquet_page_v2

**Author: Sandeep Belgavi**

Companion to the guide *PyArrow 27 Writes Parquet Data Page V2 by Default: Check Your Readers* on aicassindra.com
(https://aicassindra.com/blogs/spark/pyarrow_27_parquet_data_page_v2_default.html).

`pages.py` writes one synthetic table with the default, version 1 and version 2 data pages and three compression settings, and reports sizes and page types. `pages.py inspect` prints the page type of every column of a file, which the footer does not show.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: pages.py, measured_26.0.0.json, measured_27.0.0.json, test_pages.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer and pyarrow 27.0.0; for the comparison a second environment with pyarrow 26.0.0.

## Run

```
pip install -r requirements.txt
python pages.py my_measured.json
python pages.py inspect some_file.parquet
python -m unittest -v
```

## Expected output

`expected_output.txt`: the default pages are DATA_PAGE with 26.0.0 and DATA_PAGE_V2 with 27.0.0, and the format version is 2.6 in every file.

## Tests

Five tests: only the default changed, the format version, reading back, the header parser, and the inspector on two new files (skipped without pyarrow).

## Limitations

- A synthetic table with evenly scattered nulls; sizes for your data will differ.
- Read speed was not measured.
- The inspector reads the first data page of each column and does not support encrypted files.
