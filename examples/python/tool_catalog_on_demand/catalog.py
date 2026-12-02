"""A synthetic 120-tool catalogue for a help-desk agent at Belgavi's Book Store, and a deterministic tool search. Author: Sandeep Belgavi.

The catalogue is generated from 15 business areas and 8 operations so that its size is realistic and repeatable.
search_tools ranks definitions with BM25 over each tool's name, description and parameter names; no model and no
embedding is involved, so the same query always returns the same tools.
"""
import math
import re

AREAS = {
    'orders': ('customer book orders', ['order_id', 'customer_id']),
    'returns': ('returns of purchased books', ['return_id', 'order_id']),
    'refunds': ('refunds issued against returns or order problems', ['refund_id', 'order_id']),
    'inventory': ('stock levels of titles in the warehouse and shops', ['isbn', 'location']),
    'deliveries': ('parcel deliveries and courier tracking', ['delivery_id', 'order_id']),
    'catalogue': ('book titles, editions and metadata', ['isbn', 'edition']),
    'customers': ('customer accounts and contact preferences', ['customer_id', 'email']),
    'cases': ('help-desk cases opened by customers', ['case_id', 'customer_id']),
    'gift_cards': ('gift cards and their balances', ['card_id', 'customer_id']),
    'loyalty': ('loyalty points and member tiers', ['customer_id', 'points']),
    'reviews': ('customer reviews of books', ['review_id', 'isbn']),
    'wishlists': ('customer wishlists of titles', ['wishlist_id', 'customer_id']),
    'invoices': ('invoices for business customers', ['invoice_id', 'customer_id']),
    'events': ('author readings and shop events', ['event_id', 'shop']),
    'suppliers': ('publishers and wholesale suppliers', ['supplier_id', 'isbn']),
}
OPERATIONS = {
    'get': ('Look up one record of {what} by its identifier and return every stored field.', False),
    'search': ('Search {what} with filters and return at most 50 matches, newest first.', False),
    'create': ('Create a new record of {what}. Fails if an identical request was already accepted.', True),
    'update': ('Change fields on an existing record of {what}. Only the fields supplied are changed.', True),
    'history': ('Return the change history of one record of {what}, oldest change first.', False),
    'export': ('Export matching records of {what} as CSV for a date range, at most 10,000 rows.', False),
    'note': ('Attach an internal note to a record of {what}; notes are never shown to customers.', True),
    'summary': ('Return counts and totals of {what} for a date range, grouped by day.', False),
}
# Search keywords a reviewer adds to each definition: the words customers and agents actually use.
AREA_WORDS = {
    'orders': 'order purchase bought', 'returns': 'return returned send back damaged', 'refunds': 'refund money back reimburse',
    'inventory': 'stock available copies shop warehouse', 'deliveries': 'parcel courier shipping address tracking ships',
    'catalogue': 'title edition paperback hardback metadata pages', 'customers': 'customer account profile contact',
    'cases': 'case help desk complaint', 'gift_cards': 'gift card balance', 'loyalty': 'points member tier',
    'reviews': 'review rating', 'wishlists': 'wishlist saved titles', 'invoices': 'invoice business billing',
    'events': 'event reading author shop', 'suppliers': 'publisher supplier wholesale supplies'}
OP_WORDS = {
    'get': 'show look up where is what', 'search': 'find list which open filter', 'create': 'open new record add raise start',
    'update': 'change edit correct raise set', 'history': 'changed who when audit trail', 'export': 'csv download file',
    'note': 'remark comment private internal', 'summary': 'how many totals daily per day count'}
ALWAYS_ON = ['cases_get', 'cases_note', 'orders_get', 'customers_get', 'returns_get', 'refunds_get']


def definition(area, op):
    what, keys = AREAS[area]
    desc, writes = OPERATIONS[op]
    props = {k: {'type': 'string', 'description': f'Identifier or value of {k.replace("_", " ")}.'} for k in keys}
    required = keys[:1]
    if op in ('search', 'export', 'summary'):
        props['from_date'] = {'type': 'string', 'format': 'date', 'description': 'First day included, ISO 8601.'}
        props['to_date'] = {'type': 'string', 'format': 'date', 'description': 'Last day included, ISO 8601.'}
        required = ['from_date', 'to_date'] if op != 'search' else []
    if op in ('create', 'update'):
        props['fields'] = {'type': 'object', 'description': 'Field names and new values.', 'additionalProperties': True}
        props['idempotency_key'] = {'type': 'string', 'description': 'Client-chosen key; repeats return the first result.'}
        required = required + ['fields', 'idempotency_key']
    if op == 'note':
        props['text'] = {'type': 'string', 'maxLength': 2000, 'description': 'Note text.'}
        required = required + ['text']
    if op == 'search':
        props['status'] = {'type': 'string', 'enum': ['open', 'closed', 'any'], 'description': 'Filter by status.'}
    return {'name': f'{area}_{op}', 'description': desc.format(what=what) + (' Writes data.' if writes else ' Read-only.'),
            'input_schema': {'type': 'object', 'properties': props, 'required': required}}


CATALOG = [definition(a, o) for a in AREAS for o in OPERATIONS]
SEARCH_TOOL = {
    'name': 'search_tools',
    'description': 'Find tools for a task. Returns up to k tool definitions; call this when no loaded tool fits.',
    'input_schema': {'type': 'object', 'properties': {
        'query': {'type': 'string', 'description': 'What you need to do, in plain words.'},
        'k': {'type': 'integer', 'minimum': 1, 'maximum': 10, 'description': 'How many tools to return.'}},
        'required': ['query']}}


def words(text):
    return re.findall(r'[a-z0-9]+', text.lower().replace('_', ' '))


def keywords(tool):
    area, op = tool['name'].rsplit('_', 1)
    return AREA_WORDS[area] + ' ' + OP_WORDS[op]


def stem(ws):
    """Crude plural folding: returns -> return, deliveries -> delivery. Enough for this vocabulary."""
    out = []
    for w in ws:
        if len(w) > 4 and w.endswith('ies'):
            w = w[:-3] + 'y'
        elif len(w) > 3 and w.endswith('s') and not w.endswith('ss'):
            w = w[:-1]
        out.append(w)
    return out


class Search:
    """BM25 (k1=1.2, b=0.75) over name, description and parameter names, optionally with reviewed keywords and
    plural folding."""

    def __init__(self, tools, with_keywords=False, k1=1.2, b=0.75):
        self.fold = stem if with_keywords else (lambda ws: ws)
        self.tools = tools
        self.docs = [self.fold(words(t['name'] + ' ' + t['description'] + ' ' + ' '.join(t['input_schema']['properties'])
                                     + (' ' + keywords(t) if with_keywords else ''))) for t in tools]
        self.avg = sum(len(d) for d in self.docs) / len(self.docs)
        self.df = {}
        for d in self.docs:
            for w in set(d):
                self.df[w] = self.df.get(w, 0) + 1
        self.k1, self.b = k1, b

    def rank(self, query, k=5):
        n = len(self.docs)
        scores = []
        for i, d in enumerate(self.docs):
            s = 0.0
            for w in sorted(set(self.fold(words(query)))):
                tf = d.count(w)
                if tf:
                    idf = math.log(1 + (n - self.df[w] + 0.5) / (self.df[w] + 0.5))
                    s += idf * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            scores.append((-s, self.tools[i]['name']))
        scores.sort()
        return [name for s, name in scores[:k] if s < 0]
