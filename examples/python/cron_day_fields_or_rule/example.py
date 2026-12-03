"""When does a five-field cron schedule fire? Day-of-month OR day-of-week, and the '*/n' star rule.
Author: Sandeep Belgavi. Original teaching example, standard library only.

Two published rules decide whether the day fields are combined with OR or AND:
  cronie  : a day field counts as unrestricted ('star') if its text STARTS with '*', so '*/2' is a star.
            (cronie src/entry.c sets DOM_STAR when the first character is '*'; cron.c uses AND if either is a star.)
  robfig  : robfig/cron v3.0.1, used by Kubernetes CronJob, sets the star bit for '*' and clears it when the
            step is greater than 1, so '*/2' is restricted and the fields are combined with OR.
Both use OR when both day fields are restricted, as POSIX crontab requires.
"""
import argparse, calendar, json, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOW_NAMES = {n: i for i, n in enumerate(['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'])}


def parse_field(text, lo, hi, names=None):
    """Return the set of allowed values. Supports '*', lists, ranges, steps and three-letter day names."""
    values = set()
    for part in text.split(','):
        rng, _, step = part.partition('/')
        step = int(step) if step else 1
        if rng == '*':
            a, b = lo, hi
        else:
            ends = [names.get(x.upper(), None) if names and not x.isdigit() else int(x) for x in rng.split('-')]
            if None in ends:
                raise ValueError('unknown name in ' + part)
            a, b = ends[0], ends[-1]
            if step > 1 and len(ends) == 1:
                b = hi                       # 'N/step' means 'N-max/step'
        if not (lo <= a <= b <= hi):
            raise ValueError(f'{part} is outside {lo}-{hi}')
        values.update(range(a, b + 1, step))
    if names is not None and 7 in values:  # day 7 is Sunday too
        values.discard(7); values.add(0)
    return values


def is_star(text, rule):
    if rule == 'cronie':
        return text.startswith('*')
    if rule == 'robfig':
        return any(p.split('/')[0] in ('*', '?') and (len(p.split('/')) == 1 or int(p.split('/')[1]) == 1)
                   for p in text.split(','))
    raise ValueError('rule must be cronie or robfig')


def day_matches(dom_text, dow_text, d, rule):
    dom = parse_field(dom_text, 1, 31)
    dow = parse_field(dow_text, 0, 7, DOW_NAMES)
    in_dom, in_dow = d.day in dom, (d.isoweekday() % 7) in dow
    if is_star(dom_text, rule) or is_star(dow_text, rule):
        return in_dom and in_dow
    return in_dom or in_dow


def days_in_month(expr, year, month, rule):
    _, _, dom_text, month_text, dow_text = expr.split()
    if month not in parse_field(month_text, 1, 12):
        return []
    last = calendar.monthrange(year, month)[1]
    d0 = date(year, month, 1)
    return [(d0 + timedelta(i)).isoformat() for i in range(last) if day_matches(dom_text, dow_text, d0 + timedelta(i), rule)]


def first_weekday_guard(d, weekday=0):
    """The usual fix: schedule '1-7 * *' (or every Monday) and exit unless today is the first Monday."""
    return d.weekday() == weekday and d.day <= 7


FIXTURES = ['0 9 1-7 * MON', '0 9 */2 * MON', '0 9 1-31/2 * MON', '0 9 * * MON', '0 9 1,15 * FRI', '0 9 1-7 * *']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--year', type=int, default=2026)
    ap.add_argument('--month', type=int, default=12)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    out = {'month': f'{a.year}-{a.month:02}', 'schedules': []}
    for expr in FIXTURES:
        row = {'expr': expr}
        for rule in ('cronie', 'robfig'):
            days = days_in_month(expr, a.year, a.month, rule)
            row[rule] = {'runs': len(days), 'days': [x[-2:] for x in days]}
        out['schedules'].append(row)
    d0 = date(a.year, a.month, 1)
    out['first_monday_guard'] = [(d0 + timedelta(i)).isoformat() for i in range(calendar.monthrange(a.year, a.month)[1]) if first_weekday_guard(d0 + timedelta(i))]
    text = json.dumps(out, indent=2)
    if a.write:
        (HERE / 'expected.json').write_text(text + '\n', encoding='utf-8')
    print(text)


if __name__ == '__main__':
    sys.exit(main())
