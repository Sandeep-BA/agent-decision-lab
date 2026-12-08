"""Send the same help-desk note with different content types and report the status codes.

Author: Sandeep Belgavi. In-process only (FastAPI TestClient). Usage: python probe.py > my-run.json
"""
import json

import fastapi
import pydantic
import starlette
from fastapi.testclient import TestClient

from app import build_app, find_json_params

PAYLOAD = json.dumps({"case_id": "CASE-4410", "text": "Refund approved"})


def run() -> dict:
    app, notes = build_app()
    client = TestClient(app)
    rows = []

    def probe(label, path, **kw):
        r = client.post(path, **kw)
        rows.append({"probe": label, "path": path, "status": r.status_code})

    probe("typed body, application/json", "/cases/note", content=PAYLOAD, headers={"Content-Type": "application/json"})
    probe("typed body, text/plain", "/cases/note", content=PAYLOAD, headers={"Content-Type": "text/plain"})
    probe("typed body, no content type", "/cases/note", content=PAYLOAD, headers={})
    probe("Json[Note] body, application/json object", "/cases/note-json", content=PAYLOAD,
          headers={"Content-Type": "application/json"})
    probe("Json[Note] body, application/json string", "/cases/note-json", content=json.dumps(PAYLOAD),
          headers={"Content-Type": "application/json"})
    probe("Json[Note] body, text/plain", "/cases/note-json", content=PAYLOAD, headers={"Content-Type": "text/plain"})
    probe("Json[Note] body, no content type", "/cases/note-json", content=PAYLOAD, headers={})
    probe("Json[Note] form field, urlencoded", "/cases/note-form", data={"note": PAYLOAD})
    probe("Json[Note] form field, multipart", "/cases/note-form", files={"note": (None, PAYLOAD)})
    probe("guarded form, other origin", "/cases/note-form-guarded", data={"note": PAYLOAD},
          headers={"Origin": "https://other.example"})
    probe("guarded form, own origin", "/cases/note-form-guarded", data={"note": PAYLOAD},
          headers={"Origin": "http://localhost:8000"})
    return {"versions": {"fastapi": fastapi.__version__, "pydantic": pydantic.__version__,
                         "starlette": starlette.__version__},
            "rows": rows, "stored": [kind for kind, _ in notes],
            "json_params": [list(x) for x in find_json_params(app)]}


if __name__ == "__main__":
    print(json.dumps(run(), indent=1))
