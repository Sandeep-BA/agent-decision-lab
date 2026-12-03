"""Show how each Retry-After form is turned into a wait when the client clock is 2 minutes fast. Author: Sandeep Belgavi.

    python demo.py           # print the table
    python demo.py --write   # refresh expected.json
Synthetic values only; nothing is sent over the network.
"""
import json, random, sys
from datetime import datetime, timezone
from pathlib import Path
from retry_after import retry_after_seconds, next_wait

HERE = Path(__file__).resolve().parent
CLIENT_NOW = datetime(2026, 11, 28, 10, 2, 0, tzinfo=timezone.utc)   # the client's clock runs 2 minutes fast
SERVER_DATE = 'Sat, 28 Nov 2026 10:00:00 GMT'                       # the response's Date header
VALUES = [
    ('seconds', '120'),
    ('seconds with spaces', ' 120 '),
    ('IMF-fixdate', 'Sat, 28 Nov 2026 10:02:00 GMT'),
    ('RFC 850 date', 'Saturday, 28-Nov-26 10:02:00 GMT'),
    ('asctime date', 'Sat Nov 28 10:02:00 2026'),
    ('date in the past', 'Sat, 28 Nov 2026 09:59:00 GMT'),
    ('very long wait', '86400'),
    ('negative number', '-5'),
    ('fraction', '1.5'),
    ('text', 'soon'),
]


def table():
    rows = []
    for label, value in VALUES:
        with_date = retry_after_seconds(value, CLIENT_NOW, SERVER_DATE)
        local_only = retry_after_seconds(value, CLIENT_NOW)
        wait, source = next_wait(value, CLIENT_NOW, attempt=3, rng=random.Random(28), server_date=SERVER_DATE)
        rows.append({'form': label, 'value': value, 'seconds_using_server_date': with_date,
                     'seconds_using_client_clock_only': local_only, 'next_wait': wait, 'wait_source': source})
    return {'client_now': CLIENT_NOW.isoformat(), 'server_date': SERVER_DATE, 'cap_seconds': 300.0, 'rows': rows}


if __name__ == '__main__':
    out = table()
    if '--write' in sys.argv:
        (HERE / 'expected.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8', newline='\n')
        print('expected.json written')
    else:
        print(f"client clock {out['client_now']}, server Date {out['server_date']}, cap {out['cap_seconds']} s")
        for r in out['rows']:
            print(f"{r['form']:20} {r['value']!r:36} server-date {r['seconds_using_server_date']!s:>6}  "
                  f"client-only {r['seconds_using_client_clock_only']!s:>6}  wait {r['next_wait']:>7} ({r['wait_source']})")
