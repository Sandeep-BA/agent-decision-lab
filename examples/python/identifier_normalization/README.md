# Two Accounts That Look Like One: Normalize Unicode Usernames Before Comparing Them

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Two Accounts That Look Like One: Normalize Unicode Usernames Before Comparing Them* (https://aicassindra.com/blogs/security/unicode_identifier_normalization_precis.html).

`usernames.py` compares how exact comparison, NFC, NFKC, lower-casing then NFC, and NFKC with casefold treat nine look-alike username pairs, and implements `username_key()` in the order of the RFC 8265 UsernameCaseMapped profile (width mapping, an IdentifierClass check, lower-casing, NFC, non-empty). `register()` stores names in SQLite with a unique index on the key.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install. Results depend on the Unicode version of your Python build; the recording used Python 3.13 (Unicode 15.1.0).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: case, fullwidth letters and composed versus decomposed accents share one key; the ligature and the Angstrom sign are rejected as HasCompat characters; "straße" and "strasse" stay distinct under lower-casing but merge under casefold; the Cyrillic look-alike is not merged by any method; zero-width and trailing spaces are rejected; registering "jenya" after "Jenya", decomposed "José" after the composed form, and "Geetha" after its fullwidth form fails as a duplicate.

## Limitations

The IdentifierClass check is an approximation for teaching and the Bidi Rule is not implemented (right-to-left strings are rejected). Use a maintained PRECIS implementation in production. All data is synthetic. Views are my own and do not represent any employer, past or present.
