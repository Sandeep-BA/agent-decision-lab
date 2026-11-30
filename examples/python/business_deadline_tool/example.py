"""Five synthetic deliveries: the tool's deadline versus two shortcuts, plus the reply guard. Author: Sandeep Belgavi."""
from datetime import datetime, timezone
import json
from deadline import STORE, return_deadline, naive_calendar_days, naive_business_days_utc, check_reply

CASES = [
    ('CASE-2101 Jenya, ordinary weekday', '2026-10-23T16:30:00', 'Europe/London'),
    ('CASE-2102 Tanishka, after the cut-off', '2026-10-23T17:30:00', 'Europe/London'),
    ('CASE-2103 Geetha, cut-off in store time but not in UTC', '2026-06-05T17:30:00', 'Europe/London'),
    ('CASE-2104 Dinky, across the year-end holidays', '2026-12-18T10:00:00', 'Europe/London'),
    ('CASE-2105 Hansini, customer in Asia/Kolkata', '2026-10-23T16:30:00', 'Asia/Kolkata'),
]


def main():
    out = {'calendar_version': STORE.version, 'cases': []}
    for label, ts, tz in CASES:
        at = datetime.fromisoformat(ts).replace(tzinfo=timezone.utc)
        r = return_deadline(at, customer_tz=tz)
        out['cases'].append({'case': label, 'delivered_utc': ts + 'Z',
                             'effective_delivery_date': r['effective_delivery_date'], 'adjustments': r['adjustments'],
                             'deadline_store_time': r['deadline_store_time'], 'customer_text': r['customer_text'],
                             'shortcut_calendar_days': naive_calendar_days(at),
                             'shortcut_utc_business_days': naive_business_days_utc(at)})
    r = return_deadline(datetime(2026, 10, 23, 16, 30, tzinfo=timezone.utc), customer_tz='Asia/Kolkata')
    good = f"You can request a return until {r['customer_text']}."
    bad = f"You can request a return until {r['customer_text']}, so any time before Friday 6 November is fine."
    out['guard'] = {'quoted_reply': check_reply(good, r), 'reply_with_an_extra_date': check_reply(bad, r),
                    'reply_without_the_tool_date': check_reply('You have two weeks to return it.', r)}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
