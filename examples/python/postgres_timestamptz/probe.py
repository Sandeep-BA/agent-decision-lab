"""Measure what timestamp and timestamptz store and return on a live PostgreSQL server. Author: Sandeep Belgavi.

Run:  PG_DSN="host=127.0.0.1 port=5432 dbname=postgres user=postgres" python probe.py > my-result.json
Use a scratch database: the probe creates and drops one table, timestamptz_probe, and changes only session settings.
Every row is a synthetic Belgavi's Book Store event; no real data is involved.
"""
import json
import os
import sys

import psycopg


def q(cur, sql, args=None):
    cur.execute(sql, args)
    return cur.fetchall()


def one(cur, sql, args=None):
    return q(cur, sql, args)[0][0]


def main():
    dsn = os.environ.get('PG_DSN')
    if not dsn:
        sys.exit('Set PG_DSN to a scratch PostgreSQL database (see .env.example).')
    out = {}
    with psycopg.connect(dsn, autocommit=True) as conn:
        cur = conn.cursor()
        out['server_version'] = one(cur, 'show server_version')
        cur.execute('drop table if exists timestamptz_probe')
        cur.execute('create table timestamptz_probe (id int primary key, note text, ts timestamp, tstz timestamptz)')

        # 1. The same literal written in an Indian session, read back from a London session and a New York session.
        cur.execute("set timezone = 'Asia/Kolkata'")
        cur.execute("insert into timestamptz_probe values (1, 'order paid', '2026-11-19 09:30:00', '2026-11-19 09:30:00')")
        reads = {}
        for zone in ('Asia/Kolkata', 'Europe/London', 'America/New_York'):
            cur.execute(f"set timezone = '{zone}'")
            ts, tstz, ets, etstz = q(cur, "select ts::text, tstz::text, extract(epoch from ts)::bigint, extract(epoch from tstz)::bigint from timestamptz_probe where id = 1")[0]
            reads[zone] = {'ts': ts, 'tstz': tstz, 'epoch_ts': ets, 'epoch_tstz': etstz}
        out['same_row_three_sessions'] = reads

        # 2. A literal with an explicit offset: kept for timestamptz, silently dropped for timestamp.
        cur.execute("set timezone = 'UTC'")
        cur.execute("insert into timestamptz_probe values (2, 'offset literal', '2026-11-19 09:30:00+05:30', '2026-11-19 09:30:00+05:30')")
        out['offset_literal_utc_session'] = dict(zip(('ts', 'tstz'), q(cur, 'select ts::text, tstz::text from timestamptz_probe where id = 2')[0]))

        # 3. Casting timestamp to timestamptz uses the session zone, so the same stored digits become different instants.
        casts = {}
        for zone in ('Asia/Kolkata', 'UTC'):
            cur.execute(f"set timezone = '{zone}'")
            casts[zone] = one(cur, "select extract(epoch from ts::timestamptz)::bigint from timestamptz_probe where id = 1")
        out['cast_ts_to_tstz_epoch'] = casts
        out['cast_epoch_difference_hours'] = (casts['UTC'] - casts['Asia/Kolkata']) / 3600

        # 4. Comparing the two columns compares after an implicit cast in the session zone.
        eq = {}
        for zone in ('Asia/Kolkata', 'UTC'):
            cur.execute(f"set timezone = '{zone}'")
            eq[zone] = one(cur, 'select ts = tstz from timestamptz_probe where id = 1')
        out['ts_equals_tstz_by_session'] = eq

        # 5. AT TIME ZONE goes in opposite directions for the two types, and POSIX-style offsets have inverted signs.
        cur.execute("set timezone = 'UTC'")
        out['at_time_zone'] = {
            'timestamp_at_kolkata_gives_tstz': one(cur, "select (timestamp '2026-11-19 09:30:00' at time zone 'Asia/Kolkata')::text"),
            'tstz_at_kolkata_gives_timestamp': one(cur, "select (timestamptz '2026-11-19 04:00:00+00' at time zone 'Asia/Kolkata')::text"),
            'applied_twice_to_timestamp': one(cur, "select ((timestamp '2026-11-19 09:30:00' at time zone 'Asia/Kolkata') at time zone 'Asia/Kolkata')::text"),
            'posix_plus_0530_string': one(cur, "select (timestamptz '2026-11-19 04:00:00+00' at time zone '+05:30')::text"),
            'interval_plus_0530': one(cur, "select (timestamptz '2026-11-19 04:00:00+00' at time zone interval '+05:30')::text"),
        }

        # 6. Local times around Europe/London transitions in 2026: the spring hour does not exist, the autumn hour repeats.
        cur.execute("set timezone = 'UTC'")
        out['london_dst'] = {
            'spring_0130_missing': one(cur, "select (timestamp '2026-03-29 01:30:00' at time zone 'Europe/London')::text"),
            'autumn_0130_repeated': one(cur, "select (timestamp '2026-10-25 01:30:00' at time zone 'Europe/London')::text"),
            'autumn_first_0130_utc': '2026-10-25 00:30:00+00',
            'autumn_second_0130_utc': '2026-10-25 01:30:00+00',
            'autumn_both_render_as': [one(cur, "select (timestamptz '2026-10-25 00:30:00+00' at time zone 'Europe/London')::text"),
                                       one(cur, "select (timestamptz '2026-10-25 01:30:00+00' at time zone 'Europe/London')::text")],
            'day_length_hours_oct25': one(cur, "select extract(epoch from (timestamp '2026-10-26 00:00' at time zone 'Europe/London') - (timestamp '2026-10-25 00:00' at time zone 'Europe/London'))::int / 3600"),
        }
        cur.execute("set timezone = 'Europe/London'")
        out['london_dst']['plus_1_day'] = one(cur, "select (timestamptz '2026-10-24 12:00:00+01' + interval '1 day')::text")
        out['london_dst']['plus_24_hours'] = one(cur, "select (timestamptz '2026-10-24 12:00:00+01' + interval '24 hours')::text")

        # 7. Grouping instants by calendar day depends on the session zone: orders paid near midnight.
        cur.execute("set timezone = 'UTC'")
        cur.execute("insert into timestamptz_probe (id, note, tstz) values (10, 'paid', '2026-11-18 18:10:00+00'), (11, 'paid', '2026-11-18 19:05:00+00'), (12, 'paid', '2026-11-19 02:00:00+00'), (13, 'paid', '2026-11-19 20:00:00+00')")
        days = {}
        for zone in ('UTC', 'Asia/Kolkata'):
            cur.execute(f"set timezone = '{zone}'")
            days[zone] = {str(d): n for d, n in q(cur, "select tstz::date, count(*) from timestamptz_probe where id >= 10 group by 1 order by 1")}
        cur.execute("set timezone = 'UTC'")
        days['explicit_kolkata_in_utc_session'] = {str(d): n for d, n in q(cur, "select (tstz at time zone 'Asia/Kolkata')::date, count(*) from timestamptz_probe where id >= 10 group by 1 order by 1")}
        out['orders_per_day'] = days

        # 8. Storage size is the same; timestamptz does not store the zone name.
        out['bytes'] = dict(zip(('ts', 'tstz'), q(cur, 'select pg_column_size(ts), pg_column_size(tstz) from timestamptz_probe where id = 1')[0]))
        cur.execute('drop table timestamptz_probe')
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2, default=str))
