"""Agent memory notes with provenance, an offline review pass and one writer per page. Author: Sandeep Belgavi.

Turns three practices from Anthropic's 6 November 2026 memory study into checks you can run: every note cites
the transcript line it came from and quotes it; an offline pass (the study calls it dreaming) re-reads the cited
line and flags notes the source does not support; concurrent writers get separate pages. Synthetic help-desk
data for Belgavi's Book Store; no model is called, so the review here is a deterministic quote check, not a
model judging notes. Standard library only.
"""
import json, random

TRANSCRIPTS = {
    'CASE-5101': ['Customer asks about returning a damaged atlas.',
                  'Policy check: Lantern Press accepts returns within 14 days of delivery.',
                  'Refund approved by Geetha after photo review.'],
    'CASE-5102': ['Customer asks for a gift receipt.',
                  'Policy check: Harbour Books accepts returns within 30 days of delivery.'],
    'CASE-5103': ['Order BK-1003 shipped from the Pune store.',
                  'Courier note: the Pune store is closed on Sundays.'],
}

NOTES = [
    {'id': 'N1', 'page': 'publishers/lantern-press.md', 'claim': 'Lantern Press returns window is 14 days',
     'source': ['CASE-5101', 1], 'quote': 'Lantern Press accepts returns within 14 days of delivery'},
    {'id': 'N2', 'page': 'publishers/harbour-books.md', 'claim': 'Harbour Books returns window is 30 days',
     'source': ['CASE-5102', 1], 'quote': 'Harbour Books accepts returns within 30 days of delivery'},
    {'id': 'N3', 'page': 'publishers/lantern-press.md', 'claim': 'Lantern Press returns window is 30 days',
     'source': ['CASE-5102', 1], 'quote': 'Harbour Books accepts returns within 30 days of delivery'},
    {'id': 'N4', 'page': 'stores/pune.md', 'claim': 'Pune store is closed on Sundays',
     'source': ['CASE-5103', 1], 'quote': 'the Pune store is closed on Sundays'},
    {'id': 'N5', 'page': 'stores/pune.md', 'claim': 'Pune store opens at 9', 'source': None, 'quote': None},
]


def review(notes, transcripts):
    """Offline pass: the quote must appear verbatim on the cited line, and every name and number in the claim
    must appear in the quote. Anything else is flagged for correction, never silently kept."""
    out = []
    for n in notes:
        if not n['source']:
            out.append({'id': n['id'], 'verdict': 'flag: no source cited'}); continue
        case, line = n['source']
        text = transcripts.get(case, [])[line] if line < len(transcripts.get(case, [])) else ''
        if n['quote'] not in text:
            out.append({'id': n['id'], 'verdict': 'flag: quote not on the cited line'}); continue
        words = [w for w in n['claim'].replace(',', ' ').split() if w[0].isupper() or w[0].isdigit()]
        missing = [w for w in words if w not in n['quote']]
        out.append({'id': n['id'], 'verdict': 'supported' if not missing else 'flag: claim says ' + ', '.join(missing) + ' but the quote does not'})
    return out


def always_loaded_index(notes, budget_chars=600):
    """The small layer loaded into every session: one line per page, only supported notes, within a budget."""
    ok = {r['id'] for r in review(notes, TRANSCRIPTS) if r['verdict'] == 'supported'}
    pages = {}
    for n in notes:
        if n['id'] in ok:
            pages.setdefault(n['page'], []).append(n['claim'])
    lines = [f"{p}: {'; '.join(c)}" for p, c in sorted(pages.items())]
    text = '\n'.join(lines)
    return {'lines': lines, 'chars': len(text), 'within_budget': len(text) <= budget_chars}


TERMS = {f'publisher-{i}': {'window_days': [14, 30, 45][i % 3], 'restocking_fee': [0, 5, 10][i % 3], 'contact': f'returns{i}@pub.example'}
         for i in range(6)}


def concurrent_writers(shared, seed=11):
    """Three agents each extract the terms of two publishers and write them at interleaved times.
    shared=True: each writer reads the whole table, adds its rows and writes the whole table back.
    shared=False: each publisher has its own page, written by exactly one agent."""
    rng = random.Random(seed)
    agents = {a: [f'publisher-{2 * a}', f'publisher-{2 * a + 1}'] for a in range(3)}
    store, ops = {}, []
    for a, pubs in agents.items():
        for p in pubs:
            r = rng.random()
            ops.append((r, 'read', a, p))
            ops.append((r + 0.3, 'write', a, p))
    ops.sort()
    snapshot = {}
    for _, kind, a, p in ops:
        if shared:
            if kind == 'read':
                snapshot[(a, p)] = dict(store.get('table', {}))
            else:
                table = snapshot[(a, p)]
                table[p] = TERMS[p]
                store['table'] = table  # whole-table write: replaces whatever others wrote since the read
        elif kind == 'write':
            store[p] = TERMS[p]
    kept = store.get('table', {}) if shared else store
    facts = sum(len(v) for v in kept.values())
    return {'pages': 1 if shared else len(store), 'facts_kept': facts, 'facts_expected': sum(len(v) for v in TERMS.values())}


def scenario():
    return {'review': review(NOTES, TRANSCRIPTS), 'index': always_loaded_index(NOTES),
            'shared_table': concurrent_writers(True), 'page_per_publisher': concurrent_writers(False)}


if __name__ == '__main__':
    print(json.dumps(scenario(), indent=2))
