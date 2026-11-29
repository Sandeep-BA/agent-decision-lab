# Retrieve the Current Policy, Not the Most Similar One: Supersession Metadata for RAG

Author: **Sandeep Belgavi**.

Original teaching example for https://aicassindra.com/blogs/ai/rag_superseded_document_versions.html.

`example.py` scores a synthetic policy corpus of the fictional Belgavi's Book Store with a small bag-of-words cosine retriever and compares four strategies: similarity only, demoting superseded chunks, keeping only versions valid today, and keeping versions valid on the as-of date of the question. Every chunk carries `valid_from` and `valid_to`.

## Prerequisites

CPython 3.11 or newer.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: similarity only 3 of 8 correct (5 answers from an older version), demotion 4 of 8, current-only 6 of 8 (both as-of questions wrong), as-of filtering 8 of 8.

## Limitations

A lexical scorer on eight questions. The as-of date comes from the fixture, which stands for the order record; parsing dates out of free text is not attempted. All data is synthetic. Views are my own and do not represent any employer, past or present.
