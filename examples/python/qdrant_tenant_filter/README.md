# qdrant_tenant_filter

**Author: Sandeep Belgavi**

Companion to the guide *Qdrant 1.21 require_tenant_filter: Reject Unscoped Reads in a Multitenant Collection* on aicassindra.com
(https://aicassindra.com/blogs/ai-data/qdrant_1_21_require_tenant_filter.html).

`probe.py` creates a collection with an `is_tenant` payload index on `store_id`, turns on strict mode with `require_tenant_filter`, and sends fifteen queries, scrolls, counts, facets, retrieves and deletes. `measured.json` is the recorded result from Qdrant 1.21.0. The server refuses requests with no top-level `must` match on the tenant key, but accepts a `must` match that lists every tenant: that is scoped by syntax and unscoped in effect. `scope_check.py` encodes both views, what the server accepts and whether the request is really limited to the caller's tenant, so an application can check the second one itself.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, scope_check.py, measured.json, measured_extra.txt, test_scope_check.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only. The probe needs a disposable local Qdrant 1.21.0 (recorded with the Windows release binary on port 6391); it creates and deletes its own collection.

## Run

```
python scope_check.py
python -m unittest -v
QDRANT_URL=http://127.0.0.1:6391 python probe.py my_measured.json
```

## Expected output

See `expected_output.txt`: four request shapes, what the server accepts and whether each is scoped to the caller.

## Tests

Five tests: `scope_check` matches every recorded server decision, operations the server does not check were accepted, a filter naming every tenant passes the server, a wrong tenant passes the server but not the caller check, and the extra probe results.

## Limitations

- One local single-node run of 1.21.0; distributed mode, JWT RBAC and the REST and gRPC clients were not compared.
- `measured_extra.txt` shows that strict mode without an `is_tenant` index does not refuse an unfiltered query.
- `scope_check` reads only the request JSON; it cannot know which tenant the caller really is. Pass that from your auth layer.
