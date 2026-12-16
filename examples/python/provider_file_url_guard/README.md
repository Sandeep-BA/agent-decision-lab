# provider_file_url_guard

**Author: Sandeep Belgavi**

Companion to the guide *Pydantic AI 2.80: Provider File URLs Turn Chat History Into a Confused Deputy* on
aicassindra.com (https://aicassindra.com/blogs/llm_security/pydantic_ai_2_80_provider_file_url_confused_deputy.html).

Pydantic AI advisory GHSA-hhg5-78fg-8wp7 (published December 9, 2026, fixed in 2.80.0) describes client-submitted
file URLs that a model integration passes to the provider as file references, which the provider then reads with
the application's credentials.

- `sanitize_probe.py` builds one synthetic user message per URL form and runs the library's default
  `pydantic_ai.messages.sanitize_messages`, as a UI adapter does for client history. No model or provider is called.
- `resolver.py` is the resolver from the guide: clients may send a public https URL or an attachment ID the
  application issued; provider references never come from clients, and ownership is checked server-side.

The bucket and file names are synthetic Belgavi's Book Store examples; nothing is fetched.

Files: sanitize_probe.py, resolver.py, test_resolver.py, recorded_sanitize_probe.txt, requirements-2.79.0.txt,
requirements-2.80.0.txt, .env.example.

## Prerequisites

- Resolver and its tests: Python 3.10 or newer, standard library only.
- Probe: Python 3.13 recommended (recorded with 3.13.5 on Windows 11), one virtual environment per version:

```
python -m venv .venv-279 && .venv-279/bin/pip install -r requirements-2.79.0.txt
python -m venv .venv-280 && .venv-280/bin/pip install -r requirements-2.80.0.txt
```

On Windows use `.venv-279\Scripts\pip`. Both files were resolved with only packages published on or before
2026-12-12. No credentials are needed; `.env.example` is empty on purpose.

## Run

```
python -m unittest -v
.venv-279/bin/python sanitize_probe.py
.venv-280/bin/python sanitize_probe.py
.venv-280/bin/python -m unittest -v
```

2.80.0 prints `UserWarning` lines naming what it dropped and why; they go to stderr.

## Expected results

`recorded_sanitize_probe.txt`:

| Client-submitted URL form | 2.79.0 | 2.80.0 |
| --- | --- | --- |
| public https document | kept | kept |
| Gemini Files API URL | kept | dropped |
| Gemini Files API, upload host form | kept | dropped |
| bare `files/` name | kept | dropped |
| Cloud Storage https URL | kept | dropped |
| `gs://` URL | dropped | dropped |

## Tests

Six tests. Five always run and pass on Python 3.13.5: a public https URL passes, eight provider-reference and
non-https forms are refused (including `file://` and plain `http`), an owned attachment resolves, another user's
attachment is reported as unknown, and the error does not echo the refused reference. The sixth runs only when
`pydantic-ai-slim` is installed and checks the installed version against the recording; it passed in both pinned
environments.

## Limitations

- The probe exercises the default `sanitize_messages` settings only; `allow_uploaded_files` and
  `allowed_file_url_schemes` change the result.
- Which URL a given model integration downloads or passes on as a reference is decided by each model class; the
  probe does not call any model.
- The resolver is a pattern, not a drop-in: wire it to your own attachment store and ownership rules.
