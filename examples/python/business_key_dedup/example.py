"""A re-planning agent and the duplicate return it creates, with and without a business key. Author: Sandeep Belgavi.

Run: python example.py   (prints JSON matching expected.json)
"""
import json, os, tempfile, threading
import returns

ORDER, ISBN, ISBN_HYPHENS = 'ORD-1042', '9780306406157', '978-0-306-40615-7'


def story(with_business_key, normalise=True):
    db = returns.connect()
    if with_business_key:
        returns.add_business_key(db)
    steps = [
        ('run-1/step-3', ISBN, 'agent run 1 opens a return for a damaged copy'),
        ('run-1/step-3', ISBN, 'the same call retried after a timeout'),
        ('run-2/step-2', ISBN, 'the run restarts and re-plans; a new request id'),
        ('desk/geetha-1', ISBN_HYPHENS, 'Geetha opens one from the help desk, ISBN typed with hyphens'),
    ]
    out = []
    for request_id, isbn, note in steps:
        rid, outcome = returns.create_return(db, request_id, ORDER, isbn, 'damaged', request_id.split('/')[0], normalise=normalise)
        out.append({'request_id': request_id, 'note': note, 'return_id': rid, 'outcome': outcome})
    first = out[0]['return_id']
    returns.close(db, first)
    rid, outcome = returns.create_return(db, 'run-7/step-1', ORDER, ISBN, 'second copy damaged', 'run-7')
    out.append({'request_id': 'run-7/step-1', 'note': 'after the first return is refunded, a new return for the same item', 'return_id': rid, 'outcome': outcome})
    return {'steps': out, 'open_returns_before_close': len({s['return_id'] for s in out[:4]})}


def race(n=6):
    path = os.path.join(tempfile.mkdtemp(), 'race.db')
    db = returns.connect(path)
    returns.add_business_key(db)
    db.close()
    barrier, outcomes = threading.Barrier(n), []

    def worker(i):
        c = returns.connect(path)
        barrier.wait()
        outcomes.append(returns.create_return(c, f'agent-{i}/step-1', ORDER, ISBN, 'damaged', f'agent-{i}')[1])
        c.close()
    ts = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return {'created': outcomes.count('created'), 'existing': outcomes.count('existing')}


if __name__ == '__main__':
    print(json.dumps({'request_id_only': story(False), 'business_key': story(True),
                      'business_key_without_isbn_normalisation': story(True, normalise=False),
                      'six_concurrent_agents': race()}, indent=1))
