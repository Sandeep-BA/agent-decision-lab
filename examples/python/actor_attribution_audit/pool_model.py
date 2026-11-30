"""A stdlib model of one pooled database session reused by consecutive requests, to show why actor settings
must be transaction-local. Author: Sandeep Belgavi. Mirrors what audit.sql recorded on PostgreSQL 18.4.

Session-level SET survives COMMIT and is inherited by the next request on the same connection; set_config(...,
true) (SET LOCAL) ends with the transaction. The audit trigger refuses a change with no actor.
"""
import json


class Session:
    def __init__(self):
        self.session = {}
        self.local = None

    def begin(self):
        self.local = {}

    def commit(self):
        self.local = None

    def set_session(self, **kv):
        self.session.update(kv)

    def set_local(self, **kv):
        if self.local is None:
            raise RuntimeError('set_config(..., true) outside a transaction has no lasting effect')
        self.local.update(kv)

    def reset_all(self):
        self.session.clear()

    def setting(self, k):
        if self.local is not None and k in self.local:
            return self.local[k]
        return self.session.get(k)


def audit_row(s, refund_id, new_status):
    actor_type, actor_id = s.setting('actor_type'), s.setting('actor_id')
    if not actor_type or not actor_id:
        return {'refund': refund_id, 'error': 'changed without an actor'}
    if actor_type == 'agent' and not (s.setting('on_behalf_of') and s.setting('run_id')):
        return {'refund': refund_id, 'error': 'agent change needs on_behalf_of and run_id'}
    return {'refund': refund_id, 'status': new_status, 'actor_type': actor_type, 'actor_id': actor_id,
            'on_behalf_of': s.setting('on_behalf_of'), 'run_id': s.setting('run_id')}


def requests(style):
    """Three requests on one pooled session: an agent acting for Geetha, then Jenya's own change, then a job.
    Only the first request sets anything. style is 'local' (per transaction) or 'session' (SET)."""
    s, out = Session(), []
    agent = dict(actor_type='agent', actor_id='refund-agent', on_behalf_of='geetha', run_id='run-7f3a')
    s.begin()
    (s.set_local if style == 'local' else s.set_session)(**agent)
    out.append(audit_row(s, 1, 'approved'))
    s.commit()
    s.begin()
    out.append(audit_row(s, 2, 'rejected'))      # Jenya's request forgot to set its actor
    s.commit()
    s.begin()
    out.append(audit_row(s, 3, 'approved'))      # a nightly job, also unset
    s.commit()
    return out


def requests_with_pool_reset():
    s, out = Session(), []
    s.begin()
    s.set_session(actor_type='agent', actor_id='refund-agent', on_behalf_of='geetha', run_id='run-7f3a')
    out.append(audit_row(s, 1, 'approved'))
    s.commit()
    s.reset_all()                                # what a pool's reset query (DISCARD ALL or RESET ALL) does on check-in
    s.begin()
    out.append(audit_row(s, 2, 'rejected'))
    s.commit()
    return out


def build():
    return {'transaction_local': requests('local'), 'session_level': requests('session'), 'session_level_with_pool_reset': requests_with_pool_reset()}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
