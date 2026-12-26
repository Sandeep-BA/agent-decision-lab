"""How pydantic treats one unknown enum value inside a list. Author: Sandeep Belgavi."""
import json
from enum import Enum
from typing import Annotated, Literal

import pydantic
from pydantic import BaseModel, BeforeValidator, TypeAdapter, ValidationError


class Status(str, Enum):
    open = "open"
    refunded = "refunded"


class Strict(BaseModel):
    id: str
    status: Status


class Unknown(BaseModel):
    kind: Literal["unknown"] = "unknown"
    raw: str


def read_status(value):
    return value if value in {s.value for s in Status} else {"kind": "unknown", "raw": value}


class Tolerant(BaseModel):
    id: str
    status: Annotated[Status | Unknown, BeforeValidator(read_status)]


PAYLOAD = [{"id": "CASE-2601", "status": "open"}, {"id": "CASE-2602", "status": "awaiting_supplier"},
           {"id": "CASE-2603", "status": "refunded"}, {"id": "CASE-2604", "status": "open"}]


def main():
    out = {"pydantic": pydantic.VERSION}
    try:
        TypeAdapter(list[Strict]).validate_python(PAYLOAD)
    except ValidationError as e:
        err = e.errors()[0]
        out["strict_list"] = {"rows_returned": 0, "errors": e.error_count(), "loc": list(err["loc"]), "msg": err["msg"]}
    rows = TypeAdapter(list[Tolerant]).validate_python(PAYLOAD)
    out["tolerant_list"] = [r.model_dump(mode="json") for r in rows]
    out["json_schema_enum"] = Strict.model_json_schema()["$defs"]["Status"]["enum"]
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
