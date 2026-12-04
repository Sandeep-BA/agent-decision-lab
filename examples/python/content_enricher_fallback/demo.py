"""Enrich Agent Messages Without Letting Models Rewrite Trusted Fields. Author: Sandeep Belgavi. Synthetic inputs only."""
import copy, json
ALLOWED={'summary','suggested_category','evidence_ids'}
def enrich(event,proposal):
    result=copy.deepcopy(event)
    status='accepted'
    if not isinstance(proposal,dict) or set(proposal)!=ALLOWED:status='rejected_fields'
    elif not isinstance(proposal['summary'],str) or not 1<=len(proposal['summary'])<=160:status='rejected_summary'
    elif proposal['suggested_category'] not in ('parser','configuration','unknown'):status='rejected_category'
    elif not isinstance(proposal['evidence_ids'],list) or not proposal['evidence_ids'] or any(not isinstance(x,str) or x not in event['evidence'] for x in proposal['evidence_ids']):status='rejected_evidence'
    result['enrichment']={'status':status}
    if status=='accepted':result['enrichment'].update(copy.deepcopy(proposal))
    else:result['enrichment'].update(summary='Artifact requires inspection',suggested_category='unknown')
    return result
def run():
    event={'artifact_id':'A-17','digest':'synthetic-digest','evidence':{'D-1':'parser unavailable'}}
    good={'summary':'Parser unavailable','suggested_category':'parser','evidence_ids':['D-1']}
    assert enrich(event,good)['enrichment']['status']=='accepted'
    for bad in [{**good,'digest':'replacement'},{**good,'evidence_ids':['missing']},{**good,'evidence_ids':[{}]},{**good,'summary':'x'*161},{**good,'suggested_category':'execute'}]:
        r=enrich(event,bad);assert r['digest']==event['digest'];assert r['enrichment']['status']!='accepted'
    assert 'enrichment' not in event
    return {'tested':True,'accepted':enrich(event,good),'rejected':enrich(event,{**good,'digest':'replacement'})}

if __name__=='__main__':print(json.dumps(run(),indent=2))
