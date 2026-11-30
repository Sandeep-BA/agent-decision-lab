# Route Exact Identifiers Around Vector Search: Embeddings Score Near-Identical ISBNs as Matches

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Route Exact Identifiers Around Vector Search: Embeddings Score Near-Identical ISBNs as Matches* (https://aicassindra.com/blogs/llm/retrieval_exact_identifier_routing.html).

`example.py` holds the identifier router (case ids and ISBN-13 with check digit), an exact index over eight synthetic case notes in `fixtures.json`, and a summary of `recorded_live_output.json`, which `live_probe.py` produced against `all-minilm`. The offline tests never call a server.

## Prerequisites

CPython 3.11 or newer. The offline example and tests use the standard library only. The live probe needs a local Ollama server with `all-minilm` pulled (recorded with Ollama 0.40.18).

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
python live_probe.py > recorded_live_output.json   # optional, needs Ollama
```

## Expected output

`expected.json`: recorded cosine 0.975 between two different valid ISBNs versus 0.533 for "refund request" and "return request"; vector top-1 correct for 5 of 8 case queries and 1 of 8 ISBN queries; routed exact lookup correct for 16 of 16.

## Limitations

One small embedding model, eight notes and sixteen questions: a demonstration of the mechanism, not a benchmark. The ISBNs are invented but carry valid check digits. All data is synthetic. Views are my own and do not represent any employer, past or present.
