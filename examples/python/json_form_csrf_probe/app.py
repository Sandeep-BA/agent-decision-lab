"""FastAPI endpoints for the Json[...] content-type probe, a same-origin guard and a route scanner.

Author: Sandeep Belgavi. Synthetic Belgavi's Book Store help-desk notes. Recorded with fastapi 0.165.2,
pydantic 2.14.4, starlette 1.10.0 (see requirements.txt). Nothing here listens on a network port; the
probe and tests use FastAPI's in-process TestClient.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Body, Depends, FastAPI, Form, HTTPException, Request
from pydantic import BaseModel, Json


class Note(BaseModel):
    case_id: str
    text: str


ALLOWED_ORIGINS = {"http://localhost:8000", "http://127.0.0.1:8000"}


def same_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        raise HTTPException(status_code=403, detail="cross-origin request refused")


def build_app() -> tuple[FastAPI, list]:
    app, notes = FastAPI(), []

    @app.post("/cases/note")
    def add_note(note: Note):
        notes.append(("typed", note.case_id))
        return {"stored": note.case_id}

    @app.post("/cases/note-json")
    def add_note_json(note: Annotated[Json[Note], Body()]):
        notes.append(("json-body", note.case_id))
        return {"stored": note.case_id}

    @app.post("/cases/note-form")
    def add_note_form(note: Annotated[Json[Note], Form()], channel: Annotated[str, Form()] = "web"):
        notes.append(("json-form", note.case_id))
        return {"stored": note.case_id}

    @app.post("/cases/note-form-guarded", dependencies=[Depends(same_origin)])
    def add_note_form_guarded(note: Annotated[Json[Note], Form()], channel: Annotated[str, Form()] = "web"):
        notes.append(("json-form-guarded", note.case_id))
        return {"stored": note.case_id}

    return app, notes


def find_json_params(app) -> list[tuple[str, str, str]]:
    """Report parameters whose annotation is Pydantic Json[...]. Reads FastAPI internals (`dependant`)."""
    found = []
    for route in app.routes:
        dependant = getattr(route, "dependant", None)
        if dependant is None:
            continue
        for p in dependant.body_params + dependant.query_params:
            if any(m is Json or isinstance(m, Json) for m in p.field_info.metadata):
                found.append((route.path, p.name, type(p.field_info).__name__))
    return found
