# Binding Request JSON Onto a Model Lets Clients Set Fields You Never Offered: Mass Assignment and Explicit Input Models

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Binding Request JSON Onto a Model Lets Clients Set Fields You Never Offered: Mass Assignment and Explicit Input Models* (https://aicassindra.com/blogs/security/mass_assignment_input_allowlist.html).

`binding.py` applies a profile-update request body to a synthetic Belgavi's Book Store customer record three ways: a binder that copies every key (case-insensitive and nested), the same binder behind a denylist written before two fields were added, and an explicit pydantic input model for the one operation (extra fields forbidden, strict types). `fixtures/corpus.json` holds eleven request bodies, A00 legitimate and A01 to A10 hostile or malformed.

## Prerequisites

CPython 3.11 or newer and the pinned `pydantic`. No credentials are needed; `.env.example` lists the only optional setting, if any.

## Commands

From this directory:

```text
python -m pip install -r requirements.txt
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: binding everything lets A01 to A08 change protected fields and stores the unknown key from A09; the denylist still lets A02, A04, A05, A06 and A08 through (case variants, nested objects and fields added after it was written); the input model changes no protected field, rejects A01 to A10 and accepts A00.

## Limitations

One endpoint and one record shape. Framework binders differ, so test the one you use with the same corpus. All data is synthetic. Views are my own and do not represent any employer, past or present.
