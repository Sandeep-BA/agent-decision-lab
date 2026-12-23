"""Synthetic memory facts for the deduplication measurement. Author: Sandeep Belgavi.

Each pair is (stored fact, new fact, kind). kind is 'same' when the new fact restates the
stored one, and 'changed' when it replaces a value, so merging it would lose information.
All facts are invented for Belgavi's Book Store.
"""
PAIRS = [
    ('Geetha prefers to be contacted by email.', 'Geetha likes us to reach out by email.', 'same'),
    ('Geetha prefers to be contacted by email.', 'Geetha prefers to be contacted by phone.', 'changed'),
    ('Jenya wants paperback editions only.', 'Jenya only buys paperbacks.', 'same'),
    ('Jenya wants paperback editions only.', 'Jenya wants hardcover editions only.', 'changed'),
    ('Tanishka lives at 14 Lake Road.', 'Tanishka has moved to 41 Lake Road.', 'changed'),
    ('Tanishka lives at 14 Lake Road.', 'Tanishka resides at 14 Lake Road.', 'same'),
    ('Dinky asked us to ship orders on Mondays.', 'Dinky wants orders shipped every Monday.', 'same'),
    ('Dinky asked us to ship orders on Mondays.', 'Dinky asked us to ship orders on Fridays.', 'changed'),
    ('Hansini is allowed a return window of 30 days.', 'Hansini has a 30 day return window.', 'same'),
    ('Hansini is allowed a return window of 30 days.', 'Hansini is allowed a return window of 60 days.', 'changed'),
    ('Geetha does not want gift wrapping.', 'Geetha wants gift wrapping.', 'changed'),
    ('Geetha does not want gift wrapping.', 'Geetha asked us not to gift wrap any orders.', 'same'),
    ('Jenya reads mystery novels.', 'Jenya enjoys mystery novels.', 'same'),
    ('Jenya reads mystery novels.', 'Jenya no longer reads mystery novels.', 'changed'),
    ('Tanishka pays with a store credit balance.', 'Tanishka pays by card, not store credit.', 'changed'),
    ('Tanishka pays with a store credit balance.', 'Tanishka uses the store credit balance to pay.', 'same'),
    ('Dinky orders five copies for the reading club each month.', 'Dinky orders fifteen copies for the reading club each month.', 'changed'),
    ('Dinky orders five copies for the reading club each month.', 'Each month Dinky buys five copies for the reading club.', 'same'),
    ('Hansini wants invoices in English.', 'Hansini wants invoices in Kannada.', 'changed'),
    ('Hansini wants invoices in English.', 'Hansini asked for English invoices.', 'same'),
    ('Geetha opened CASE-9531 about a late delivery.', 'Geetha opened CASE-9513 about a late delivery.', 'changed'),
    ('Geetha opened CASE-9531 about a late delivery.', 'CASE-9531 was opened by Geetha because a delivery was late.', 'same'),
    ('Jenya is subscribed to the monthly newsletter.', 'Jenya unsubscribed from the monthly newsletter.', 'changed'),
    ('Jenya is subscribed to the monthly newsletter.', 'Jenya gets our monthly newsletter.', 'same'),
]
