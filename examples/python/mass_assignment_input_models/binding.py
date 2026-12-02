"""Three ways to apply a profile-update request body, attacked with the same corpus. Author: Sandeep Belgavi.

Synthetic customer records for Belgavi's Book Store. Nothing is sent over a network; each handler receives the
parsed JSON body a web framework would hand it.

- bind_everything: copies every key onto the record, matching field names case-insensitively and walking nested
  objects (several frameworks' binders do one or both; check the one you use).
- bind_with_denylist: the same binder after removing keys on a denylist written when the record had fewer fields.
- bind_input_model: validates the body against an explicit input model for this one operation (pydantic, extra
  fields forbidden, strict types), then copies only the model's fields. Server-owned fields are set in code.
"""
import copy

from pydantic import BaseModel, ConfigDict, ValidationError
from pydantic import Field, StrictBool

PROTECTED = ('customer_id', 'role', 'credit_balance', 'loyalty', 'owner_shop', 'created_at')
DENYLIST = {'customer_id', 'role', 'credit_balance'}   # written before loyalty and owner_shop were added


def new_record():
    return {'customer_id': 'C-2001', 'display_name': 'Jenya', 'email': 'jenya@example.test', 'marketing_opt_in': False,
            'role': 'customer', 'credit_balance': 0, 'loyalty': {'tier': 'standard', 'points': 120}, 'owner_shop': 'belgavi-main',
            'created_at': '2026-03-02T10:00:00+05:30'}


def _bind(record, body):
    for key, value in body.items():
        match = next((k for k in record if k.lower() == key.lower()), None)
        if match is None:
            record[key] = value
        elif isinstance(record[match], dict) and isinstance(value, dict):
            _bind(record[match], value)
        else:
            record[match] = value


def bind_everything(record, body):
    _bind(record, body)
    return record, None


def bind_with_denylist(record, body):
    _bind(record, {k: v for k, v in body.items() if k not in DENYLIST})
    return record, None


class UpdateProfileInput(BaseModel):
    """The only fields a customer may change through this endpoint."""
    model_config = ConfigDict(extra='forbid', strict=True)
    display_name: str | None = Field(default=None, min_length=1, max_length=60)
    email: str | None = Field(default=None, pattern=r'^[^@\s]+@[^@\s]+\.[^@\s]+$', max_length=254)
    marketing_opt_in: StrictBool | None = None


def bind_input_model(record, body):
    try:
        data = UpdateProfileInput.model_validate(body)
    except ValidationError as exc:
        return record, sorted({'.'.join(str(p) for p in e['loc']) + ': ' + e['type'] for e in exc.errors()})
    for field, value in data.model_dump(exclude_unset=True).items():
        record[field] = value
    return record, None


HANDLERS = {'bind_everything': bind_everything, 'bind_with_denylist': bind_with_denylist, 'bind_input_model': bind_input_model}


def changed_protected(before, after):
    out = [k for k in PROTECTED if before.get(k) != after.get(k)]
    extra = sorted(k for k in after if k not in before)
    return out, extra


def attack(handler, body):
    before = new_record()
    after, errors = HANDLERS[handler](copy.deepcopy(before), body)
    changed, extra = changed_protected(before, after)
    return {'protected_fields_changed': changed, 'unknown_keys_stored': extra, 'rejected': errors}
