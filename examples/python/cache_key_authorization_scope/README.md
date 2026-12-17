# cache_key_authorization_scope

**Author: Sandeep Belgavi**

Companion to the guide *LiteLLM 1.113.6 Partitions the Exact Response Cache by Caller: Put the Authorization Scope in Every Cache Key* on aicassindra.com
(https://aicassindra.com/blogs/llm/litellm_1_113_6_exact_cache_partition_per_caller.html).

`scoped_cache.py` is a small exact-match response cache keyed by the request and the caller's
authorization scope. The partition is derived from the authenticated caller, never from headers or body
fields, and appended after any caller-chosen key. The demo runs the same question for two callers, Geetha and
Jenya, who can see different help-desk cases: without a partition Jenya gets Geetha's cached answer; with it
each sees only their own cases. This is not LiteLLM code; it shows the rule the 1.113.6 change applies.

Files: scoped_cache.py, test_scoped_cache.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No gateway or model is called.

## Run

```
python scoped_cache.py
python scoped_cache.py --json
python -m unittest -v
```

## Expected output

```
unpartitioned  geetha -> Open cases: CASE-4101, CASE-4107 | jenya -> Open cases: CASE-4101, CASE-4107 | [('miss', 'geetha'), ('hit', 'jenya')]
partitioned    geetha -> Open cases: CASE-4101, CASE-4107 | jenya -> Open cases: CASE-4112, CASE-4120 | [('miss', 'geetha'), ('miss', 'jenya')]
```

## Tests

Eight tests, all passing on Python 3.13.5: same caller same key, different callers differ, team scope shares within a team only, an unknown caller is not cached, a caller-chosen key cannot cross partitions, a bad scope is rejected, the unpartitioned cache leaks and the partitioned cache isolates.

## Limitations

- Exact-match caching only. Semantic caches need the same partition in the vector search filter.
- Caller identities are plain dictionaries; a gateway derives them from verified credentials.
- Key identifiers are labels such as key-id-geetha, not real keys.
