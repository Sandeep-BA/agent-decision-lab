"""Garak 0.18 Changes Default Probes and Your Evaluation Baseline. Author: Sandeep Belgavi. Synthetic inputs only."""
import hashlib,json,pathlib
def active(cache):
    probes=cache['probes']
    return {k for k,v in probes.items() if v.get('active') is True}
def compare(before,after):return {'common':sorted(before&after),'newly_active':sorted(after-before),'no_longer_active':sorted(before-after)}
def run():
    assert compare({'a','b'},{'b','c'})=={'common':['b'],'newly_active':['c'],'no_longer_active':['a']}
    root=pathlib.Path(__file__).parent
    inputs=[root/'cache-v0.17.1.json',root/'cache-v0.18.0.json']
    caches=[json.loads(p.read_text()) for p in inputs]
    sets=[active(c) for c in caches];diff=compare(*sets)
    assert len(sets[0])==93 and len(sets[1])==97
    assert sets[0]!=sets[1]
    return {'tested':True,'kind':'declared metadata, not executed probes','active_counts':list(map(len,sets)),'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},**diff}

if __name__=='__main__':print(json.dumps(run(),indent=2))
