"""Relevance labels that survive rechunking: store character spans, derive chunk relevance at eval time. Author: Sandeep Belgavi.

A deterministic keyword retriever stands in for a real one so the numbers are reproducible; the point is the
labels, not the retriever. All documents and questions are synthetic Belgavi's Book Store policies.
"""
import re

DOCS = {
    'returns': (
        "Belgavi's Book Store accepts returns of new books within 30 days of delivery. "
        "The book must be unread and in the condition it arrived, with any dust jacket. "
        "Signed copies and special orders cannot be returned unless they arrived damaged. "
        "To start a return, open a help-desk case and quote the order number. "
        "A prepaid return label is emailed within one business day of the case being opened. "
        "Refunds go back to the original payment method within 5 business days of the book reaching the warehouse. "
        "Store credit is offered instead when the original payment method has been closed. "
        "Returns that arrive after 30 days are sent back to the customer at no charge. "
        "Gift receipts allow a return for store credit only, never a refund to the buyer. "
        "Damaged deliveries are replaced first; a refund is offered only when no replacement copy exists."),
    'shipping': (
        "Standard delivery takes 4 to 7 business days inside the country. "
        "Express delivery takes 2 business days for orders placed before 2 pm. "
        "Orders over the free-shipping threshold ship at no cost with standard delivery. "
        "Preorders ship on the publication date and are charged when they ship. "
        "A tracking link is sent by email when the parcel leaves the warehouse. "
        "Parcels that cannot be delivered are held at the local depot for 10 days. "
        "After 10 days an undelivered parcel returns to the warehouse and the order is refunded in full. "
        "Address changes are possible until the parcel leaves the warehouse. "
        "Orders to remote areas may take 3 extra business days. "
        "Shipping fees are refunded only when the whole order is returned because of our error."),
    'accounts': (
        "Each customer account has one primary email address used for receipts and case updates. "
        "Passwords must be at least 12 characters long. "
        "Two-step sign-in can be turned on in the account security page. "
        "Order history is kept for 7 years for accounting reasons. "
        "Closing an account cancels open preorders and keeps the order history. "
        "Store credit expires 3 years after it is issued. "
        "Store credit cannot be transferred to another account. "
        "A help-desk agent can never see or reset a password; the customer resets it by email link. "
        "Newsletter preferences are separate from case updates, which cannot be turned off. "
        "Account data can be exported from the privacy page as a JSON file."),
}
QUESTIONS = [
    ('How long do refunds take to reach my card?', 'returns', 'within 5 business days of the book reaching the warehouse'),
    ('Can I return a signed copy?', 'returns', 'Signed copies and special orders cannot be returned unless they arrived damaged'),
    ('What happens to returns after 30 days?', 'returns', 'sent back to the customer at no charge'),
    ('How fast is express delivery?', 'shipping', 'Express delivery takes 2 business days for orders placed before 2 pm'),
    ('What happens to a parcel nobody collects?', 'shipping', 'After 10 days an undelivered parcel returns to the warehouse and the order is refunded in full'),
    ('When are shipping fees refunded?', 'shipping', 'Shipping fees are refunded only when the whole order is returned because of our error'),
    ('Does store credit expire?', 'accounts', 'Store credit expires 3 years after it is issued'),
    ('Can a help-desk agent reset my password?', 'accounts', 'A help-desk agent can never see or reset a password'),
]
STOP = set('a an the to of and or is are can my i do does what how when for in on at be by with it its which nobody'.split())


def tokens(text):
    return [t for t in re.findall(r'[a-z0-9-]+', text.lower()) if t not in STOP]


def span_labels():
    """One label per question: (doc_id, start, end) of the answer text. Computed once, stored with the eval set."""
    out = []
    for q, doc, answer in QUESTIONS:
        start = DOCS[doc].find(answer)
        if start < 0:
            raise ValueError(f'answer not found for {q!r}')
        out.append({'question': q, 'doc': doc, 'start': start, 'end': start + len(answer)})
    return out


def chunk(size, overlap):
    if not 0 <= overlap < size:
        raise ValueError('overlap must be at least 0 and smaller than size')
    out = []
    for doc, text in DOCS.items():
        i, n = 0, 0
        while i < len(text):
            out.append({'id': f'{doc}#{n}', 'doc': doc, 'start': i, 'end': min(i + size, len(text)), 'text': text[i:i + size]})
            if i + size >= len(text):
                break
            i += size - overlap
            n += 1
    return out


def retrieve(chunks, question, k):
    q = set(tokens(question))
    scored = [(-len(q & set(tokens(c['text']))), i, c) for i, c in enumerate(chunks)]
    return [c for _, _, c in sorted(scored, key=lambda x: (x[0], x[1]))[:k]]


def id_labels(chunks, labels):
    """Old-style labels: the ids of the chunks that contained each answer when the eval set was built."""
    return [{c['id'] for c in chunks if c['doc'] == l['doc'] and c['start'] <= l['start'] and l['end'] <= c['end']} for l in labels]


def relevant(c, l, rule):
    if c['doc'] != l['doc']:
        return False
    if rule == 'contains':
        return c['start'] <= l['start'] and l['end'] <= c['end']
    return min(c['end'], l['end']) - max(c['start'], l['start']) >= (l['end'] - l['start']) // 2


def evaluate(chunks, labels, frozen_ids, k=3):
    """Hit rate at k three ways: by frozen chunk ids, by spans with full containment, by spans with half overlap."""
    hits = {'by_frozen_ids': 0, 'by_span_contains': 0, 'by_span_half_overlap': 0}
    per = []
    for l, ids in zip(labels, frozen_ids):
        got = retrieve(chunks, l['question'], k)
        a = any(c['id'] in ids for c in got)
        b = any(relevant(c, l, 'contains') for c in got)
        c_ = any(relevant(c, l, 'half') for c in got)
        hits['by_frozen_ids'] += a
        hits['by_span_contains'] += b
        hits['by_span_half_overlap'] += c_
        per.append({'question': l['question'], 'frozen_ids': a, 'span_contains': b, 'span_half': c_, 'retrieved': [c['id'] for c in got]})
    return {k_: f'{v}/{len(labels)}' for k_, v in hits.items()}, per
