"""Normalizer: one translator per intake channel, one canonical case. Author: Sandeep Belgavi.

Each translator is a pure function from a raw channel payload to a CanonicalCase.
Order references are extracted by pattern and the result records whether the
reference is single, missing or ambiguous; nothing is guessed.
"""
import hashlib, json, re
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from email import message_from_string
from email.utils import parsedate_to_datetime

SCHEMA_VERSION = 1
ORDER = re.compile(r"\bORD-\d{5}\b")
REPLY_MARKER = re.compile(r"^On .+ wrote:$")


@dataclass(frozen=True)
class CanonicalCase:
    schema_version: int
    case_id: str
    channel: str
    customer_ref: str
    order_refs: tuple
    order_ref_status: str
    body_text: str
    received_at: str          # ISO 8601, UTC
    source_message_id: str
    raw_sha256: str


class InvalidMessage(ValueError):
    """Raised when no translator accepts a message; route it to a person."""


def order_refs(text):
    found = tuple(dict.fromkeys(ORDER.findall(text)))
    if not found:
        return (), "none"
    return found, ("single" if len(found) == 1 else "ambiguous")


def _digest(raw):
    data = raw if isinstance(raw, str) else json.dumps(raw, sort_keys=True)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _utc(dt):
    if dt.tzinfo is None:
        raise InvalidMessage("timestamp without a time zone")
    return dt.astimezone(timezone.utc).isoformat()


def current_email_text(body):
    kept = []
    for line in body.splitlines():
        if line == "-- " or REPLY_MARKER.match(line.strip()):
            break
        if line.startswith(">"):
            continue
        kept.append(line)
    return "\n".join(kept).strip()


def from_email(raw, case_id, accounts):
    msg = message_from_string(raw)
    if not msg["Message-ID"] or not msg["Date"] or not msg["From"]:
        raise InvalidMessage("email without Message-ID, Date or From")
    text = current_email_text(msg.get_payload())
    refs, status = order_refs(text)
    sender = msg["From"].split("<")[-1].rstrip(">").strip().lower()
    return CanonicalCase(SCHEMA_VERSION, case_id, "email", accounts[sender], refs, status, text,
                         _utc(parsedate_to_datetime(msg["Date"])), msg["Message-ID"], _digest(raw))


def from_chat(raw, case_id, accounts):
    turns = raw.get("turns")
    if not isinstance(turns, list) or "session_id" not in raw:
        raise InvalidMessage("chat payload without session_id or turns")
    last_agent = max((i for i, t in enumerate(turns) if t["role"] == "agent"), default=-1)
    text = "\n".join(t["text"] for t in turns[last_agent + 1:] if t["role"] == "customer").strip()
    refs, status = order_refs(text)
    received = datetime.fromisoformat(turns[-1]["at"])
    return CanonicalCase(SCHEMA_VERSION, case_id, "chat", accounts[raw["visitor"]], refs, status, text,
                         _utc(received), raw["session_id"] + ":" + str(len(turns)), _digest(raw))


def from_form(raw, case_id, accounts):
    if not {"submission_id", "email", "message", "submitted_at"} <= raw.keys():
        raise InvalidMessage("form without required fields")
    typed = raw.get("order_number", "").strip()
    refs, status = order_refs(typed if ORDER.fullmatch(typed) else "")
    if status == "none":
        refs, status = order_refs(raw["message"])
    return CanonicalCase(SCHEMA_VERSION, case_id, "form", accounts[raw["email"].lower()], refs, status,
                         raw["message"].strip(), _utc(datetime.fromisoformat(raw["submitted_at"])),
                         raw["submission_id"], _digest(raw))


TRANSLATORS = {("smtp", "text/plain"): from_email, ("chat-webhook", "application/json"): from_chat,
               ("form-endpoint", "application/json"): from_form}


def normalize(transport, content_type, raw, case_id, accounts):
    """Route by transport facts, never by content."""
    translator = TRANSLATORS.get((transport, content_type))
    if translator is None:
        raise InvalidMessage(f"no translator for {transport} {content_type}")
    case = translator(raw, case_id, accounts)
    validate(case)
    return case


def validate(case):
    if case.schema_version != SCHEMA_VERSION or case.channel not in ("email", "chat", "form"):
        raise InvalidMessage("schema")
    if case.order_ref_status not in ("single", "none", "ambiguous") or (case.order_ref_status == "single") != (len(case.order_refs) == 1):
        raise InvalidMessage("order reference status")
    if any(line.startswith(">") for line in case.body_text.splitlines()):
        raise InvalidMessage("quoted text left in body")
    datetime.fromisoformat(case.received_at)


def may_use_order_tools(case):
    return case.order_ref_status == "single"


def naive_last_order(raw):
    """The contrast: last order number anywhere in the raw payload."""
    text = raw if isinstance(raw, str) else json.dumps(raw)
    found = ORDER.findall(text)
    return found[-1] if found else None


def as_dict(case):
    d = asdict(case)
    d["order_refs"] = list(case.order_refs)
    return d
