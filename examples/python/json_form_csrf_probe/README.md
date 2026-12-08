# json_form_csrf_probe

**Author: Sandeep Belgavi**

Companion to the guide *A Pydantic Json Field Lets a Cross-Site Form Post JSON to FastAPI* on aicassindra.com
(https://aicassindra.com/blogs/security/fastapi_pydantic_json_form_csrf.html).

FastAPI 0.165.2 (2026-12-05) ships documentation from pull request 16866 warning against Pydantic's `Json[...]` for
request data. This probe shows why: FastAPI parses a typed JSON body only for a JSON content type, but a
`Json[Note]` body is accepted as `text/plain` or with no content type, which a cross-site page can send without a
CORS preflight, and a `Json[Note]` form field is accepted from any plain HTML form.

- `app.py`: four endpoints for synthetic Belgavi's Book Store help-desk notes, the `same_origin` dependency and
  `find_json_params`, which lists parameters declared with `Json` (it reads FastAPI's internal `dependant`).
- `probe.py`: sends the same note for CASE-4410 eleven ways through FastAPI's in-process TestClient.
- `expected_output.json`: the recorded run.
- `test_probe.py`: pins the versions and every status code.

## Prerequisites

Python 3.11 or newer and the pinned packages:

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # or .venv/bin/python on Linux and macOS
```

## Run

```
python probe.py
python -m unittest -v
```

| Endpoint | Content type | Status |
| --- | --- | --- |
| typed `Note` body | `application/json` / `text/plain` / none | 200 / 422 / 422 |
| `Json[Note]` body | `application/json` object / JSON string | 422 / 200 |
| `Json[Note]` body | `text/plain` / none | 200 / 200 |
| `Json[Note]` form field | urlencoded / multipart | 200 / 200 |
| guarded form field | `Origin: https://other.example` / own origin | 403 / 200 |

A `Json[Note]` form parameter that is the only form parameter is treated by FastAPI as a model for the whole form;
the endpoints here have a second field so the probe exercises a single JSON field.

## Limitations

- In-process TestClient only; no browser was used, so preflight and `Origin` behaviour come from the FastAPI
  documentation and the CORS rules rather than a browser run.
- `find_json_params` depends on FastAPI internals; the version test exists so a change is noticed.
- Starlette 1.10.0 prints a deprecation warning about `httpx` in its test client; it does not affect the results.
