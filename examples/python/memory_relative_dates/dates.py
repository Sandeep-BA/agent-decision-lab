"""Resolve relative dates at the moment a memory is written. Author: Sandeep Belgavi.

Standard library only. A small English resolver for teaching: it handles the phrases below and refuses the rest.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import re

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
PHRASE = re.compile(r"\b(today|yesterday|tomorrow|(?:last|next|this) (?:week|month|" + "|".join(DAYS) + r")|(\d+|a) (day|week)s? ago|in (\d+|a) (day|week)s?)\b", re.I)


@dataclass(frozen=True)
class Resolved:
    phrase: str
    start: date | None
    end: date | None      # inclusive
    note: str = ""


def month_bounds(d):
    first = d.replace(day=1)
    return first, (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)


def resolve(phrase, said_on):
    """Return the date range a phrase meant on the day it was said, or a refusal when readings disagree."""
    p = phrase.lower()
    one = {"today": 0, "yesterday": -1, "tomorrow": 1}
    if p in one:
        d = said_on + timedelta(days=one[p])
        return Resolved(phrase, d, d)
    m = re.fullmatch(r"(\d+|a) (day|week)s? ago", p) or re.fullmatch(r"in (\d+|a) (day|week)s?", p)
    if m:
        n = 1 if m[1] == "a" else int(m[1])
        d = said_on + timedelta(days=(-n if p.endswith("ago") else n) * (7 if m[2] == "week" else 1))
        return Resolved(phrase, d, d)
    which, unit = p.split(" ")
    shift = {"last": -1, "this": 0, "next": 1}[which]
    if unit == "week":
        monday = said_on - timedelta(days=said_on.weekday()) + timedelta(weeks=shift)
        return Resolved(phrase, monday, monday + timedelta(days=6), "ISO week, Monday first")
    if unit == "month":
        first, last = month_bounds(said_on)
        if shift:
            first, last = month_bounds(first - timedelta(days=1) if shift < 0 else last + timedelta(days=1))
        return Resolved(phrase, first, last)
    target = DAYS.index(unit)
    if which == "last":
        back = (said_on.weekday() - target) % 7 or 7
        return Resolved(phrase, said_on - timedelta(days=back), said_on - timedelta(days=back))
    ahead = (target - said_on.weekday()) % 7 or 7
    nearest = said_on + timedelta(days=ahead)
    in_next_week = said_on - timedelta(days=said_on.weekday()) + timedelta(weeks=1, days=target)
    if which == "next" and nearest != in_next_week:
        return Resolved(phrase, None, None, f"ambiguous: {nearest} or {in_next_week}")
    return Resolved(phrase, nearest, nearest)


def local_day(utc_instant, zone):
    return utc_instant.astimezone(ZoneInfo(zone)).date()


def write_memory(text, utc_instant, zone):
    said_on = local_day(utc_instant, zone)
    found = [resolve(m[0], said_on) for m in PHRASE.finditer(text)]
    return {"text": text, "said_at": utc_instant.isoformat(), "zone": zone, "said_on": said_on.isoformat(),
            "dates": [{"phrase": r.phrase, "start": r.start and r.start.isoformat(), "end": r.end and r.end.isoformat(), "note": r.note} for r in found],
            "needs_question": any(r.start is None for r in found)}


def naive_read(text, read_on):
    """What a reader gets when it interprets the stored phrase on the day it reads it."""
    return [resolve(m[0], read_on) for m in PHRASE.finditer(text)]


SAMPLES = ["The parcel arrived yesterday", "I can send the book back next Friday", "The refund was promised last week",
           "I ordered it 3 days ago", "Call me in a week", "The invoice was from last month"]


def main():
    said = datetime(2026, 12, 23, 20, 30, tzinfo=timezone.utc)   # 24 December 02:00 in Kolkata
    zone = "Asia/Kolkata"
    print("said on", local_day(said, zone), "(UTC day", said.date(), ")")
    read_on = date(2027, 1, 6)
    for s in SAMPLES:
        mem = write_memory(s, said, zone)
        d = mem["dates"][0]
        n = naive_read(s, read_on)[0]
        utc = resolve(d["phrase"], said.date())
        right = d["start"] and (d["start"] if d["start"] == d["end"] else d["start"] + ".." + d["end"])
        show = lambda r: r.note if r.start is None else str(r.start) if r.start == r.end else f"{r.start}..{r.end}"
        print(f"{s!r}: written {right or d['note']}; read on {read_on} {show(n)}; UTC day used {show(utc)}")


if __name__ == "__main__":
    main()
