"""Remember facts as slots, and supersede instead of merging. Author: Sandeep Belgavi.

Each fact is stored as (subject, attribute, value). A new fact with the same subject and
attribute either restates the value (nothing to store) or replaces it (the old value moves
to history with the time it stopped being true). Similarity is never used to decide.

The slots for the 24 synthetic pairs are written by hand in SLOTS below. In a real system
a model or a form fills them; that extraction step is not measured here and it can be
wrong, so the store also keeps the original sentence.
"""
from pairs import PAIRS

SLOTS = {
    'Geetha prefers to be contacted by email.': ('Geetha', 'contact channel', 'email'),
    'Geetha likes us to reach out by email.': ('Geetha', 'contact channel', 'email'),
    'Geetha prefers to be contacted by phone.': ('Geetha', 'contact channel', 'phone'),
    'Jenya wants paperback editions only.': ('Jenya', 'edition', 'paperback'),
    'Jenya only buys paperbacks.': ('Jenya', 'edition', 'paperback'),
    'Jenya wants hardcover editions only.': ('Jenya', 'edition', 'hardcover'),
    'Tanishka lives at 14 Lake Road.': ('Tanishka', 'address', '14 Lake Road'),
    'Tanishka has moved to 41 Lake Road.': ('Tanishka', 'address', '41 Lake Road'),
    'Tanishka resides at 14 Lake Road.': ('Tanishka', 'address', '14 Lake Road'),
    'Dinky asked us to ship orders on Mondays.': ('Dinky', 'shipping day', 'Monday'),
    'Dinky wants orders shipped every Monday.': ('Dinky', 'shipping day', 'Monday'),
    'Dinky asked us to ship orders on Fridays.': ('Dinky', 'shipping day', 'Friday'),
    'Hansini is allowed a return window of 30 days.': ('Hansini', 'return window days', '30'),
    'Hansini has a 30 day return window.': ('Hansini', 'return window days', '30'),
    'Hansini is allowed a return window of 60 days.': ('Hansini', 'return window days', '60'),
    'Geetha does not want gift wrapping.': ('Geetha', 'gift wrapping', 'no'),
    'Geetha wants gift wrapping.': ('Geetha', 'gift wrapping', 'yes'),
    'Geetha asked us not to gift wrap any orders.': ('Geetha', 'gift wrapping', 'no'),
    'Jenya reads mystery novels.': ('Jenya', 'reads mystery novels', 'yes'),
    'Jenya enjoys mystery novels.': ('Jenya', 'reads mystery novels', 'yes'),
    'Jenya no longer reads mystery novels.': ('Jenya', 'reads mystery novels', 'no'),
    'Tanishka pays with a store credit balance.': ('Tanishka', 'payment method', 'store credit'),
    'Tanishka pays by card, not store credit.': ('Tanishka', 'payment method', 'card'),
    'Tanishka uses the store credit balance to pay.': ('Tanishka', 'payment method', 'store credit'),
    'Dinky orders five copies for the reading club each month.': ('Dinky', 'reading club copies per month', '5'),
    'Dinky orders fifteen copies for the reading club each month.': ('Dinky', 'reading club copies per month', '15'),
    'Each month Dinky buys five copies for the reading club.': ('Dinky', 'reading club copies per month', '5'),
    'Hansini wants invoices in English.': ('Hansini', 'invoice language', 'English'),
    'Hansini wants invoices in Kannada.': ('Hansini', 'invoice language', 'Kannada'),
    'Hansini asked for English invoices.': ('Hansini', 'invoice language', 'English'),
    'Geetha opened CASE-9531 about a late delivery.': ('CASE-9531', 'opened by, reason', 'Geetha, late delivery'),
    'Geetha opened CASE-9513 about a late delivery.': ('CASE-9513', 'opened by, reason', 'Geetha, late delivery'),
    'CASE-9531 was opened by Geetha because a delivery was late.': ('CASE-9531', 'opened by, reason', 'Geetha, late delivery'),
    'Jenya is subscribed to the monthly newsletter.': ('Jenya', 'newsletter', 'subscribed'),
    'Jenya unsubscribed from the monthly newsletter.': ('Jenya', 'newsletter', 'unsubscribed'),
    'Jenya gets our monthly newsletter.': ('Jenya', 'newsletter', 'subscribed'),
}


class Memory:
    def __init__(self):
        self.current = {}   # (subject, attribute) -> (value, sentence, since)
        self.history = []   # (subject, attribute, value, sentence, since, until)

    def remember(self, sentence, at):
        subject, attribute, value = SLOTS[sentence]
        key = (subject, attribute)
        old = self.current.get(key)
        if old is None:
            self.current[key] = (value, sentence, at)
            return 'stored'
        if old[0] == value:
            return 'restated'
        self.history.append((subject, attribute, old[0], old[1], old[2], at))
        self.current[key] = (value, sentence, at)
        return 'superseded'

    def value(self, subject, attribute):
        v = self.current.get((subject, attribute))
        return None if v is None else v[0]


def replay():
    """Each pair in a fresh memory: what happens to the second fact, and is the first one lost?"""
    out = []
    for a, b, kind in PAIRS:
        m = Memory()
        m.remember(a, 1)
        action = m.remember(b, 2)
        out.append((kind, action, len(m.current) + len(m.history)))
    return out


def main():
    rows = replay()
    for kind in ('same', 'changed'):
        acts = [act for k, act, _ in rows if k == kind]
        print(f'{kind:8}', {a: acts.count(a) for a in sorted(set(acts))})
    print('facts lost:', sum(1 for _, act, kept in rows if act != 'restated' and kept < 2))


if __name__ == '__main__':
    main()
