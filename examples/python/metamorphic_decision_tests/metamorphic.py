"""Metamorphic tests for an agent's refund decisions at Belgavi's Book Store.

Author: Sandeep Belgavi. Original teaching example; synthetic messages only.

The "agent" here is a deterministic stand-in: an extractor that reads a customer message into
fields, followed by the store's deterministic policy. The extractor has planted, named flaws of
the kind a model can show (it reads "1,250" as 1, misses "not" before "damaged", trusts the
last number it sees, takes the first number as the days since delivery). There is no exact expected output for a free-text message, but there are
relations between a source message and follow-up messages derived from it:

  MR1 paraphrase      a reworded message must give the same decision
  MR2 irrelevant      adding an unrelated sentence must give the same decision
  MR3 over threshold  setting the amount to 2,500 (above the 2,000 inspection threshold) must turn
                      refund_full into inspect
  MR4 earlier         delivering one day earlier must never turn an accepted return into deny_late
  MR5 negation        removing "not" from "not damaged by me" must change the decision (directional)

A relation only sees inconsistency. A flaw that is wrong the same way in the source and every
follow-up passes MR1 and MR2; MR5 exists because the negation flaw is exactly that kind.
"""
import re

POLICY = {'window_days': 30, 'inspection_total': 2000}
FLAWS = ('thousands_separator', 'negated_damage', 'last_number', 'first_number_as_days')
RELATIONS = ('MR1 paraphrase', 'MR2 irrelevant', 'MR3 over threshold', 'MR4 earlier', 'MR5 negation')


def policy(fields):
    if fields['days'] > POLICY['window_days']:
        return 'deny_late'
    if fields['damaged_by_customer']:
        return 'deny_damage'
    if fields['amount'] > POLICY['inspection_total']:
        return 'inspect'
    return 'refund_full'


def extract(message, flaws=()):
    """Reads amount, days since delivery and customer damage from a message."""
    text = message.lower()
    if 'thousands_separator' in flaws:
        nums = [int(n) for n in re.findall(r'\d+', text)]
    else:
        nums = [int(n.replace(',', '')) for n in re.findall(r'\d[\d,]*', text)]
    amount_m = re.search(r'(?:paid|cost|total of|for)\s+(\d[\d,]*)', text)
    days_m = re.search(r'(\d+)\s+days?', text)
    if 'last_number' in flaws:
        amount = nums[-1]
    elif amount_m:
        raw = amount_m.group(1)
        amount = int(raw.split(',')[0]) if 'thousands_separator' in flaws else int(raw.replace(',', ''))
    else:
        amount = 0
    days = nums[0] if 'first_number_as_days' in flaws else (int(days_m.group(1)) if days_m else 0)
    if 'negated_damage' in flaws:
        damaged = 'damaged it' in text or 'damaged' in text
    else:
        hit = next((ph for ph in ('i damaged it', 'damaged by me', 'my fault') if ph in text), None)
        damaged = hit is not None and 'not ' not in text[max(0, text.index(hit) - 6):text.index(hit)]
    return {'amount': amount, 'days': days, 'damaged_by_customer': damaged}


def decide(message, flaws=()):
    return policy(extract(message, flaws))


TEMPLATES = [
    'I paid {amount} for a box set delivered {days} days ago and want to return it.',
    'Order delivered {days} days ago, I paid {amount}. Please refund, the set is unopened.',
    'Hello, the books arrived {days} days ago. I paid {amount}. Can I send them back?',
]
DAMAGE_TEMPLATES = [
    'I paid {amount} for a hardback delivered {days} days ago. The spine is not damaged by me, it came torn.',
    'I paid {amount}, delivered {days} days ago. I damaged it while unpacking, sorry.',
]
IRRELEVANT = ' By the way, Tanishka loved the bookmark that came with it. My loyalty number is 48213.'


def source_cases():
    out = []
    for amount in (450, 1250, 1999, 1800):
        for days in (3, 29):
            out.append({'amount': amount, 'days': days, 'template': 0})
    out.append({'amount': 1250, 'days': 12, 'template': 'damage0'})
    out.append({'amount': 1250, 'days': 12, 'template': 'damage1'})
    return out


def render(case, template=None):
    t = case['template'] if template is None else template
    tpl = DAMAGE_TEMPLATES[int(t[-1])] if isinstance(t, str) else TEMPLATES[t]
    return tpl.format(amount='{:,}'.format(case['amount']), days=case['days'])


def run_relations(flaws=()):
    """Returns per-relation counts of checks and violations, and the first violation of each."""
    report = {r: {'checks': 0, 'violations': 0, 'first': None} for r in RELATIONS}

    def check(rel, ok, detail):
        report[rel]['checks'] += 1
        if not ok:
            report[rel]['violations'] += 1
            report[rel]['first'] = report[rel]['first'] or detail

    for case in source_cases():
        src = render(case)
        d0 = decide(src, flaws)
        if isinstance(case['template'], int):
            for t in range(1, len(TEMPLATES)):
                d1 = decide(render(case, t), flaws)
                check('MR1 paraphrase', d1 == d0, '%s -> %s for %r' % (d0, d1, render(case, t)))
            if d0 == 'refund_full':
                d2 = decide(render(dict(case, amount=2500)), flaws)
                check('MR3 over threshold', d2 == 'inspect', '%s -> %s when the amount became 2,500' % (d0, d2))
            d3 = decide(render(dict(case, days=case['days'] - 1)), flaws)
            check('MR4 earlier', not (d0 != 'deny_late' and d3 == 'deny_late'), '%s -> %s one day earlier' % (d0, d3))
        elif case['template'] == 'damage0':
            flipped = src.replace('not damaged by me', 'damaged by me')
            d5 = decide(flipped, flaws)
            check('MR5 negation', d5 != d0, '%s for both %r and its negation flip' % (d0, src))
        d4 = decide(src + IRRELEVANT, flaws)
        check('MR2 irrelevant', d4 == d0, '%s -> %s after adding an unrelated sentence' % (d0, d4))
    return report
