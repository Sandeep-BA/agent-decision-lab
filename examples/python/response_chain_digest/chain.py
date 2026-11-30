"""Continue a stored provider response only when the local history it was built from is unchanged.

Author: Sandeep Belgavi. Original teaching example; an in-memory stand-in for a provider that stores responses
and lets a request continue one by id (the shape of the OpenAI Responses API previous_response_id). No provider
is called. The digest rule follows what pydantic-ai v2.67.0 (PR 12575, released 10 November 2026) does with its
history_digest: chain only from a response that recorded a digest of the history it saw, and resend the whole
history when the current local history no longer matches it.
"""
import hashlib
import json


def digest(messages):
    return hashlib.sha256(json.dumps(messages, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]


class FakeProvider:
    """Stores the full context behind each response id, as a provider-side conversation store does."""

    def __init__(self):
        self.store = {}
        self.n = 0

    def respond(self, new_messages, previous_response_id=None):
        context = json.loads(json.dumps(self.store[previous_response_id])) if previous_response_id else []
        context += json.loads(json.dumps(new_messages))   # the provider keeps its own copy
        self.n += 1
        rid = f'resp_{self.n}'
        reply = {'role': 'assistant', 'content': f'reply {self.n}'}
        self.store[rid] = context + [reply]
        return rid, dict(reply), context          # context is what the model actually saw


class Client:
    def __init__(self, provider, policy):
        assert policy in ('always_chain', 'digest', 'never_chain')
        self.p, self.policy = provider, policy
        self.history, self.last = [], None   # last = (response_id, digest of the history it was built from) or None

    def send(self, user_text):
        msg = {'role': 'user', 'content': user_text}
        chain = False
        if self.last and self.policy == 'always_chain':
            chain = True
        elif self.last and self.policy == 'digest':
            chain = self.last[1] is not None and self.last[1] == digest(self.history)
        if chain:
            rid, reply, seen = self.p.respond([msg], previous_response_id=self.last[0])
            mode, uploaded = 'chained', 1
        else:
            rid, reply, seen = self.p.respond(self.history + [msg])
            mode, uploaded = 'full history', len(self.history) + 1
        self.history += [msg, reply]
        self.last = (rid, digest(self.history))
        return {'mode': mode, 'messages_uploaded': uploaded, 'model_saw': [m['content'] for m in seen]}

    def redact(self, needle, replacement='[removed]'):
        for m in self.history:
            m['content'] = m['content'].replace(needle, replacement)

    def compact(self, keep_last):
        summary = {'role': 'user', 'content': f'Summary of {len(self.history) - keep_last} earlier messages.'}
        self.history = [summary] + self.history[-keep_last:]


def scenario(policy):
    c = Client(FakeProvider(), policy)
    steps = [c.send('Geetha asks about the refund on CASE-5101; the card ends 4417.'),
             c.send('Geetha also wants the return label emailed.')]
    c.redact('the card ends 4417')
    steps.append(c.send('Draft the reply.'))
    c.compact(keep_last=2)
    steps.append(c.send('Shorten it.'))
    leaks = sum('4417' in ' '.join(s['model_saw']) for s in steps[2:])
    return {'policy': policy, 'steps': steps, 'requests_after_redaction_that_still_saw_the_card': leaks,
            'messages_uploaded': [s['messages_uploaded'] for s in steps]}


def build():
    return {p: scenario(p) for p in ('always_chain', 'digest', 'never_chain')}


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
