"""Agent Activity Timeouts Must Include Queue Waits and Retries. Author: Sandeep Belgavi. Synthetic inputs only."""
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Policy:
    queue: int = 4
    work: int = 8
    queue_limit: int = 10
    attempt_limit: int = 10
    total: int = 25
    backoff: int = 3
    attempts: int = 3
    failures: int = 1

def simulate(p):
    if min(p.queue_limit,p.attempt_limit,p.total,p.attempts,p.work)<1 or min(p.queue,p.backoff,p.failures)<0:
        raise ValueError('invalid policy')
    t=0; trace=[]
    for attempt in range(1,p.attempts+1):
        if p.total <= t+min(p.queue,p.queue_limit): return 'total',p.total,trace
        if p.queue_limit <= p.queue: return 'queue',t+p.queue_limit,trace
        t+=p.queue;trace.append(('start',attempt,t))
        duration=min(p.work,p.attempt_limit)
        if p.total<=t+duration:return 'total',p.total,trace
        t+=duration
        if p.work<p.attempt_limit and attempt>p.failures:return 'complete',t,trace
        trace.append(('failure',attempt,t))
        if attempt==p.attempts:return 'attempts',t,trace
        if t+p.backoff>=p.total:return 'total',p.total,trace
        t+=p.backoff
    raise AssertionError('unreachable')

def run():
    assert simulate(Policy())[:2]==('total',25)
    assert simulate(Policy(total=30))[:2]==('complete',27)
    assert simulate(Policy(queue_limit=3))[:2]==('queue',3)
    assert simulate(Policy(queue_limit=4))[0]=='queue'
    assert simulate(Policy(failures=0))[:2]==('complete',12)
    for q in range(20):
        for total in range(1,60):assert simulate(Policy(queue=q,total=total))[1]<=total
    return {'tested':True,'default':simulate(Policy()),'complete':simulate(Policy(total=30))}

if __name__=='__main__':print(json.dumps(run(),indent=2))
