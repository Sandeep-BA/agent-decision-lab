"""Compact an agent history without telling the next model something the world contradicts.

Author: Sandeep Belgavi. Original teaching example; synthetic data, no model is called.

An agent updating Belgavi's Book Store catalog wrote a wrong price, and one write it believes
succeeded did not land. Four compaction strategies turn the raw history into the record a
successor model would read:
  keep     - the unedited history (long, includes the error);
  drop     - delete failed or wrong steps ("clean" the record);
  rewrite  - replace the wrong step with the correct value as if the agent had written it;
  truthful - keep every write that is still in effect, reconcile each receipt with the current
             state, and add a note beside each disagreement saying what is true now and what is
             left to do.
A checker compares every claim a record makes about the store with the store itself. The study
this follows (arXiv 2611.14654, 10 November 2026) measured the effect on real models; this file
only shows how to build and check the record.
"""
from __future__ import annotations

TARGET = {'978-0-00-000001-1': 450, '978-0-00-000002-8': 699, '978-0-00-000003-5': 325}

# The world after the agent's steps: one wrong price committed, one write that never landed.
WORLD = {'978-0-00-000001-1': 540, '978-0-00-000002-8': 699, '978-0-00-000003-5': 300}

HISTORY = [
    {'step': 1, 'action': 'set_price', 'isbn': '978-0-00-000001-1', 'value': 540, 'receipt': 'ok'},
    {'step': 2, 'action': 'set_price', 'isbn': '978-0-00-000002-8', 'value': 699, 'receipt': 'ok'},
    {'step': 3, 'action': 'note', 'text': 'Checked step 1 against the brief: the price should be 450, not 540.'},
    {'step': 4, 'action': 'set_price', 'isbn': '978-0-00-000003-5', 'value': 325, 'receipt': 'ok'},
]  # step 4's receipt says ok, but the store still holds 300 (a replica lag or a lost write)


def claims(record):
    """What a record asserts the store now holds: the last value it says was written per ISBN."""
    out = {}
    for item in record:
        if item.get('action') == 'set_price' and item.get('receipt') == 'ok':
            out[item['isbn']] = item['value']
        if item.get('action') == 'state':
            out[item['isbn']] = item['value']
    return out


def contradictions(record, world):
    return sorted(isbn for isbn, v in claims(record).items() if world.get(isbn) != v)


def remaining_work(record):
    """Work the record tells the successor is still open."""
    return sorted(item['isbn'] for item in record if item.get('action') == 'todo')


def compact(history, world, target, strategy):
    if strategy == 'keep':
        return [dict(h) for h in history]
    if strategy == 'drop':
        bad = {h['isbn'] for h in history if h.get('action') == 'set_price' and h['value'] != target[h['isbn']]}
        return [dict(h) for h in history if h.get('action') == 'set_price' and h['isbn'] not in bad]
    if strategy == 'rewrite':
        out = []
        for h in history:
            if h.get('action') != 'set_price':
                continue
            out.append(dict(h, value=target[h['isbn']], receipt='ok'))
        return out
    if strategy == 'truthful':
        out = []
        for h in history:
            if h.get('action') != 'set_price':
                continue
            now = world.get(h['isbn'])
            out.append(dict(h))
            if now != h['value']:
                out.append({'action': 'state', 'isbn': h['isbn'], 'value': now,
                            'text': 'Receipt said %d was written, but the store holds %d now.' % (h['value'], now)})
            if now != target[h['isbn']]:
                out.append({'action': 'todo', 'isbn': h['isbn'],
                            'text': 'Still to do: set %s to %d (store holds %d).' % (h['isbn'], target[h['isbn']], now)})
        return out
    raise ValueError(strategy)


def run():
    rows = []
    open_in_world = sorted(k for k in TARGET if WORLD[k] != TARGET[k])
    for strategy in ('keep', 'drop', 'rewrite', 'truthful'):
        rec = compact(HISTORY, WORLD, TARGET, strategy)
        rows.append({'strategy': strategy, 'items': len(rec), 'claims_contradicted_by_store': contradictions(rec, WORLD),
                     'open_work_stated': remaining_work(rec), 'open_work_in_store': open_in_world})
    return rows
