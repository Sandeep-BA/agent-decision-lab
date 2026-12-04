"""Trim Agent History Without Breaking Tool Calls and Results. Author: Sandeep Belgavi. Synthetic inputs only."""
import json
def fixture():
    return [dict(turn=i,kind=k,cost=c,id=str(i) if k in ('call','result') else None)
            for i,costs in enumerate(((5,10,20,5),(5,35,8,2),(5,10,40,5)),1)
            for k,c in zip(('user','call','result','assistant'),costs)]
def errors(messages):
    seen=set();pending=set();out=[]
    for m in messages:
        key=(m['turn'],m['id'])
        if m['kind']=='call':
            if key in seen:out.append('duplicate')
            seen.add(key);pending.add(key)
        if m['kind']=='result':
            if key not in pending:out.append('orphan')
            else:pending.remove(key)
    return out+['missing']*len(pending)
def trim(budget,policy):
    if budget<30:raise ValueError('fixed cost exceeds budget')
    rows=fixture();groups=[[m for m in rows if m['turn']==t] for t in (1,2,3)]
    units=groups if policy=='turns' else [[m] for m in rows]
    kept=[];used=0
    for unit in reversed(units):
        cost=sum(m['cost'] for m in unit)
        if used+cost>budget-30:break
        kept=unit+kept;used+=cost
    if policy=='repair':
        complete={g[0]['turn'] for g in groups if all(m in kept for m in g)}
        kept=[m for m in kept if m['turn'] in complete]
    return {'kept':kept,'total':30+sum(m['cost'] for m in kept),'errors':errors(kept)}
def run():
    assert trim(100,'naive')['errors']==['orphan']
    assert trim(100,'turns')['total']==90
    assert trim(80,'turns')['kept']==[]
    for budget in range(30,221):
        for policy in ('turns','repair'):
            r=trim(budget,policy);assert not r['errors'];assert r['total']<=budget
    return {'tested':True,'naive':trim(100,'naive'),'complete':trim(100,'turns')}

if __name__=='__main__':print(json.dumps(run(),indent=2))
