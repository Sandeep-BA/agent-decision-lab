# ADK Python Sessions Paused on 2.10 Could Not Resume After Fenced JSON: One Parser for Live and Replay

Author: **Sandeep Belgavi**.

Original teaching example, companion to *ADK Python Sessions Paused on 2.10 Could Not Resume After Fenced JSON: One Parser for Live and Replay* (https://aicassindra.com/blogs/adk/adk_python_resume_fenced_json_rehydration.html).

`example.py` is a tiny stand-in for a workflow engine, not ADK code. A schema-typed step stores either the raw model text or the parsed output, pauses, and resumes by replaying the stored result. It runs every combination of three replies, two storage shapes and two replay parsers, and shows that only the old storage shape with a replay parser that lacks fence handling fails. `measured-adk-2.10-resume.md` records the real pause on google-adk 2.10.0 and resume on 2.13.0, on the parent of the fix and on commit f4fa73e.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13.5 on Windows 11). Standard library only; nothing to install. The measured ADK run additionally used uv and the packages named in measured-adk-2.10-resume.md.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json` holds the result matrix.

## Limitations

The engine is a model of the storage shapes described in google/adk-python issue 7971. The measured run used the issue reporter's reproduction script, which is not copied here. All data is synthetic. Views are my own and do not represent any employer, past or present.
