# Measured: pause on google-adk 2.10.0, resume on later versions

Author: **Sandeep Belgavi**. Recorded on Windows 11 with CPython 3.13.5 and uv.

The reproduction script is the one published in [google/adk-python issue 7971](https://github.com/google/adk-python/issues/7971) by its reporter. It is not copied here; fetch it from the issue. It uses a scripted `BaseLlm` that replies with fenced JSON, an `LlmAgent` with `output_schema`, a `RequestInput` pause and a SQLite `DatabaseSessionService`, so no API key or model call is involved.

One session was paused on 2.10.0. Each resume ran on a fresh copy of that session database.

| Paused on | Resumed on | Result |
| --- | --- | --- |
| google-adk 2.10.0 | google-adk 2.13.0 (PyPI) | `WorkflowDataError: Validation failed for rehydrated output against schema` ... `Invalid JSON: expected value at line 1 column 1` |
| google-adk 2.10.0 | commit d5ecb990ff1a (parent of the fix) | same `WorkflowDataError` |
| google-adk 2.10.0 | commit f4fa73e80894 (fix, 2026-11-04 00:12 UTC) | `approve got: {'title': 'Weekly', 'bullets': ['one']}` and `resumed output: {'digest': {'title': 'Weekly', 'bullets': ['one']}, 'approved': True}` |

Commands, from a directory holding the issue's `repro.py`:

```text
uv run --no-project --with google-adk==2.10.0 --with "sqlalchemy[asyncio]>=2" --with aiosqlite python repro.py pause sessions.db state.json
uv run --no-project --with google-adk==2.13.0 --with "sqlalchemy[asyncio]>=2" --with aiosqlite python repro.py resume s2.db st2.json
uv run --no-project --with "google-adk @ git+https://github.com/google/adk-python@f4fa73e80894c4c1d532c8dfa8c19962dd8927c2" --with "sqlalchemy[asyncio]>=2" --with aiosqlite python repro.py resume s2.db st2.json
```

`s2.db` and `st2.json` are copies of `sessions.db` and `state.json` made before each resume. The package built from commit f4fa73e still reports version 2.13.0, because the fix was on main and not in a tagged release when it landed.
