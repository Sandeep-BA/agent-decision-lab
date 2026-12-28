"""Record how one FastAPI version validates string parameters. Author: Sandeep Belgavi."""
import json
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum, IntEnum
from typing import Annotated, Literal
from uuid import UUID

import fastapi
import pydantic
from fastapi import Body, Cookie, FastAPI, Form, Header, Path, Query
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class Shelf(IntEnum):
    front = 1
    back = 2


class Status(str, Enum):
    open = "open"


class Page(BaseModel):
    limit: int | str


TYPES = {
    "int": int, "int strict": Annotated[int, Field(strict=True)], "float strict": Annotated[float, Field(strict=True)],
    "bool": bool, "bool strict": Annotated[bool, Field(strict=True)], "Decimal strict": Annotated[Decimal, Field(strict=True)],
    "date": date, "date strict": Annotated[date, Field(strict=True)], "datetime strict": Annotated[datetime, Field(strict=True)],
    "UUID strict": Annotated[UUID, Field(strict=True)], "timedelta": timedelta, "IntEnum": Shelf, "str Enum strict": Annotated[Status, Field(strict=True)],
    "int | str": int | str, "str | int": str | int, "UUID | str": UUID | str, "date | str": date | str, "bool | str": bool | str,
    "int | None": int | None, "bool | int": bool | int, "int | float": int | float, "Decimal | str": Decimal | str,
    "Literal[1, 2]": Literal[1, 2], "Literal['1'] | int": Literal["1"] | int, "bytes": bytes, "str": str,
}
UID = "12345678-1234-5678-1234-567812345678"
VALUES = {
    "int": ["5", " 5 ", "5.0", "1_000"], "int strict": ["5"], "float strict": ["2.5"], "bool": ["1", "yes"], "bool strict": ["true", "1"],
    "Decimal strict": ["19.90"], "date": ["2026-12-28"], "date strict": ["2026-12-28"], "datetime strict": ["2026-12-28T10:00:00", "2026-12-28"],
    "UUID strict": [UID], "timedelta": ["PT5M", "300"], "IntEnum": ["1"], "str Enum strict": ["open"], "int | str": ["42", "0042", "CASE-42", "4e2"],
    "str | int": ["42"], "UUID | str": [UID, "1" * 32], "date | str": ["2026-12-28", "1735344000"], "bool | str": ["true", "no", "1"], "int | None": ["5", "", "null"],
    "bool | int": ["1", "0", "7"], "int | float": ["1", "1.0"], "Decimal | str": ["19.90"], "Literal[1, 2]": ["1"], "Literal['1'] | int": ["1"],
    "bytes": ["ab"], "str": ["42"],
}


def call(kind, tp, value):
    app = FastAPI()
    where = {"query": Query, "path": Path, "header": Header, "cookie": Cookie, "form": Form, "json body": Body}[kind]

    @app.post("/{x}" if kind == "path" else "/")
    def read(x: Annotated[tp, where()]):
        return {"type": type(x).__name__, "value": repr(x)}

    c = TestClient(app)
    if kind == "query":
        r = c.post("/", params={"x": value})
    elif kind == "path":
        r = c.post("/" + value)
    elif kind == "header":
        r = c.post("/", headers={"x": value})
    elif kind == "cookie":
        r = c.post("/", headers={"cookie": f"x={value}"})
    elif kind == "form":
        r = c.post("/", data={"x": value})
    else:
        r = c.post("/", json=value)
    if r.status_code == 200:
        return f"{r.json()['type']} {r.json()['value']}"
    return f"{r.status_code} {r.json()['detail'][0]['type']}"


def containers():
    app = FastAPI()

    @app.get("/")
    def read(ids: Annotated[list[int | str], Query()], page: Annotated[int | str, Query()]):
        return [ids, page]

    @app.get("/model")
    def model(p: Annotated[Page, Query()]):
        return p.limit

    c = TestClient(app)
    return {"list and single": c.get("/?ids=1&ids=2&page=3").json(), "model field": c.get("/model?limit=3").json()}


if __name__ == "__main__":
    out = {"fastapi": fastapi.__version__, "pydantic": pydantic.VERSION, "python": sys.version.split()[0],
           "query": {t: {v: call("query", TYPES[t], v) for v in vs} for t, vs in VALUES.items()},
           "places for int | str = 42": {k: call(k, int | str, "42") for k in ("query", "path", "header", "cookie", "form", "json body")},
           "containers": containers()}
    print(json.dumps(out, indent=1))
