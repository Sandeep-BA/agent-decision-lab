"""Twelve synthetic help-desk messages and a strict validator. Author: Sandeep Belgavi."""
import json
import re

SYSTEM = ('Read the message of a customer of a book store. Reply with one JSON object and nothing else, no code fence. Keys: "case" (string such as CASE-1234), '
          '"reason" (one of "damaged", "late", "wrong_item", "other"), "date" (the day named in the message as YYYY-MM-DD), "books" (integer, number of books concerned).')
TASKS = [
    {"text": "CASE-5101: two of the books I ordered arrived with bent covers on 3 December 2026.", "want": {"case": "CASE-5101", "reason": "damaged", "date": "2026-12-03", "books": 2}},
    {"text": "Hello, about CASE-5102. My novel was promised for December 9th, 2026 and it is still not here.", "want": {"case": "CASE-5102", "reason": "late", "date": "2026-12-09", "books": 1}},
    {"text": "I got an atlas instead of a cookbook on 11/12/2026 (day first). Case 5103.", "want": {"case": "CASE-5103", "reason": "wrong_item", "date": "2026-12-11", "books": 1}},
    {"text": "case-5104. All three volumes were soaked when they came on 14 Dec 2026.", "want": {"case": "CASE-5104", "reason": "damaged", "date": "2026-12-14", "books": 3}},
    {"text": "CASE-5105, please change my invoice address, the invoice is from 1 December 2026 and covers a dozen books.", "want": {"case": "CASE-5105", "reason": "other", "date": "2026-12-01", "books": 12}},
    {"text": "The second half of my order, four books, is overdue since 2026-12-05. Reference CASE-5106.", "want": {"case": "CASE-5106", "reason": "late", "date": "2026-12-05", "books": 4}},
    {"text": "CASE-5107: a pair of dictionaries, torn pages, delivered on the 18th of December 2026.", "want": {"case": "CASE-5107", "reason": "damaged", "date": "2026-12-18", "books": 2}},
    {"text": "I wanted the paperback and received the hardcover on Dec 20, 2026. CASE-5108.", "want": {"case": "CASE-5108", "reason": "wrong_item", "date": "2026-12-20", "books": 1}},
    {"text": "Regarding CASE-5109: five of six books came, the last one should have been here on 21 December 2026.", "want": {"case": "CASE-5109", "reason": "late", "date": "2026-12-21", "books": 1}},
    {"text": "CASE-5110. Thank you for the quick help on 22 December 2026 with my three books!", "want": {"case": "CASE-5110", "reason": "other", "date": "2026-12-22", "books": 3}},
    {"text": "My ref is CASE 5111. On 7.12.2026 (7 December) I opened the box: wrong edition of both textbooks.", "want": {"case": "CASE-5111", "reason": "wrong_item", "date": "2026-12-07", "books": 2}},
    {"text": "CASE-5112: the spine of one of the ten books broke. It arrived on December 23, 2026.", "want": {"case": "CASE-5112", "reason": "damaged", "date": "2026-12-23", "books": 1}},
]


def problems(answer, task):
    """Problems a program can see without knowing the right answer: format, keys, types and allowed values."""
    try:
        d = json.loads(answer)
    except ValueError:
        return ["the answer is not a single JSON object"]
    if not isinstance(d, dict):
        return ["the answer is not a single JSON object"]
    out = []
    if set(d) != {"case", "reason", "date", "books"}:
        out.append("the keys must be exactly case, reason, date and books")
    if not re.fullmatch(r"CASE-\d{4}", str(d.get("case"))):
        out.append("case must look like CASE-1234")
    if d.get("reason") not in ("damaged", "late", "wrong_item", "other"):
        out.append("reason must be one of damaged, late, wrong_item, other")
    if not re.fullmatch(r"2026-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", str(d.get("date"))):
        out.append("date must be YYYY-MM-DD")
    if type(d.get("books")) is not int or d.get("books", 0) < 1:
        out.append("books must be an integer of at least 1")
    return out


def correct(answer, task):
    return not problems(answer, task) and json.loads(answer) == task["want"]


SCHEMA = {"type": "object", "additionalProperties": False, "required": ["case", "reason", "date", "books"], "properties": {
    "case": {"type": "string"}, "reason": {"enum": ["damaged", "late", "wrong_item", "other"]}, "date": {"type": "string", "format": "date"}, "books": {"type": "integer"}}}


def clean(answer):
    """Repairs that need no model: remove a code fence around the object and write the case number in capitals."""
    m = re.fullmatch(r"\s*```(?:json)?\s*(\{.*\})\s*```\s*", answer, re.S)
    text = m[1] if m else answer
    try:
        d = json.loads(text)
    except ValueError:
        return answer
    if isinstance(d, dict) and isinstance(d.get("case"), str):
        d["case"] = d["case"].upper()
    return json.dumps(d)
