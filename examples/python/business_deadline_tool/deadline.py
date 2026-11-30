"""A deterministic return-deadline tool for a help-desk agent. Author: Sandeep Belgavi.

The agent never computes dates. It calls return_deadline(), quotes the customer-facing string the
tool returns, and a reply guard rejects drafts that mention any other date.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import hashlib, json, re


@dataclass(frozen=True)
class Calendar:
    """A versioned business calendar. The version is a hash of every rule input."""
    name: str
    tz: str
    holidays: tuple          # ISO dates
    weekend: tuple = (5, 6)  # Saturday, Sunday (date.weekday())
    cutoff: str = '18:00'    # deliveries at or after this local time count from the next business day

    @property
    def version(self):
        raw = json.dumps([self.name, self.tz, sorted(self.holidays), list(self.weekend), self.cutoff])
        return self.name + '@' + hashlib.sha256(raw.encode()).hexdigest()[:10]

    def is_business_day(self, d):
        return d.weekday() not in self.weekend and d.isoformat() not in self.holidays

    def next_business_day(self, d):
        d += timedelta(days=1)
        while not self.is_business_day(d):
            d += timedelta(days=1)
        return d


# Synthetic store calendar modelled on 2026-2027 bank holidays in England and Wales (check the
# official list before using real dates).
STORE = Calendar('belgavi-books-uk', 'Europe/London',
                 ('2026-08-31', '2026-12-25', '2026-12-28', '2027-01-01', '2027-03-26', '2027-03-29'))


def return_deadline(delivered_at_utc, business_days=10, calendar=STORE, customer_tz='Europe/London'):
    """Last moment a return request is accepted, with every input that decided it."""
    if delivered_at_utc.tzinfo is None:
        raise ValueError('delivered_at_utc must be timezone-aware')
    store = ZoneInfo(calendar.tz)
    local = delivered_at_utc.astimezone(store)
    effective = local.date()
    cutoff = time.fromisoformat(calendar.cutoff)
    reasons = []
    if not calendar.is_business_day(effective):
        reasons.append(f'delivered on a non-business day ({effective.isoformat()})')
        effective = calendar.next_business_day(effective)
    elif local.time() >= cutoff:
        reasons.append(f'delivered at {local.strftime("%H:%M")} store time, at or after the {calendar.cutoff} cut-off')
        effective = calendar.next_business_day(effective)
    counted, d = [], effective
    for _ in range(business_days):
        d = calendar.next_business_day(d)
        counted.append(d.isoformat())
    end_local = datetime.combine(d, time(23, 59, 59), tzinfo=store)
    end_utc = end_local.astimezone(timezone.utc)
    cust = end_utc.astimezone(ZoneInfo(customer_tz))
    return {
        'rule': f'returns-{business_days}-business-days',
        'calendar_version': calendar.version,
        'delivered_store_time': local.isoformat(),
        'effective_delivery_date': effective.isoformat(),
        'adjustments': reasons,
        'counted_business_days': counted,
        'deadline_store_time': end_local.isoformat(),
        'deadline_utc': end_utc.isoformat().replace('+00:00', 'Z'),
        'customer_tz': customer_tz,
        'customer_text': cust.strftime('%A %d %B %Y, %H:%M') + f' ({customer_tz})',
    }


def naive_calendar_days(delivered_at_utc, days=14):
    """What a model or a quick script often does: UTC date plus calendar days."""
    return (delivered_at_utc.date() + timedelta(days=days)).isoformat()


def naive_business_days_utc(delivered_at_utc, business_days=10, cutoff_hour=18):
    """Business days counted on the UTC date with the cut-off in UTC and no holidays."""
    d = delivered_at_utc.date()
    if d.weekday() >= 5 or delivered_at_utc.hour >= cutoff_hour:
        d += timedelta(days=1)
        while d.weekday() >= 5:
            d += timedelta(days=1)
    for _ in range(business_days):
        d += timedelta(days=1)
        while d.weekday() >= 5:
            d += timedelta(days=1)
    return d.isoformat()


DATE_WORDS = re.compile(r'\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b|\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December)\b|\b\d{4}-\d{2}-\d{2}\b')


def check_reply(reply, tool_result):
    """Reply guard: the draft must contain the tool's customer text and no other date expression."""
    quoted = tool_result['customer_text']
    if quoted not in reply:
        return False, 'the reply does not quote the deadline returned by the tool'
    others = DATE_WORDS.findall(reply.replace(quoted, ''))
    if others:
        return False, 'the reply mentions other dates: ' + ', '.join(others)
    return True, 'ok'
