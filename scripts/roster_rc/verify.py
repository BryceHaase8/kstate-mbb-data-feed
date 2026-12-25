import json,random,sys
from pathlib import Path
from scenario import run,np
d=json.loads(Path('candidate.json').read_text())
b=json.loads(Path('boxes.json').read_text())['live']
date=b['through']
def test(rows,**opts):return run(d,date,rows,with_bid=False,**opts)['margin']
def reject(rows,**opts):
    try:test(rows,**opts)
    except ValueError:return
    raise AssertionError('accepted invalid case')
ks={k:p['min'] for k,p in b['people'].items() if k.endswith(':2306')}
base=[(k,200*m/sum(ks.values())) for k,m in ks.items()]
assert abs(test(base)-sum(d['teams']['2306']))<1e-7
try:run(d,'bad',base)
except ValueError:pass
else:raise AssertionError('stale')
pool=sorted(d['players']);rng=random.Random(23)
for _ in range(3000):
    keys=rng.sample(pool,11)
    rows=[(k,20) for k in keys[:10]]
    a=test(rows)
    assert a==test(rows[::-1]+[(keys[10],0)])
    gap=sum(d['players'][keys[10]])-sum(d['players'][keys[0]])
    for m in [.01,20]:
        c=test(rows[1:]+[(keys[0],20-m),(keys[10],m)])
        assert abs(c-a-m*d['scale']*gap/40)<1e-8
    assert c==test(rows[1:]+[(keys[10],20)])
reject(rows[:-1]);reject(rows+[(keys[0],0)])
reject(rows[1:]+[('bad',20)])
for kind in ('ranked','unranked','juco','dii','international','unknown'):
    test(rows[1:]+[('new-A',20)],new={'new-A':kind})
reject(rows[3:]+[('new-A',30),('new-B',30)],new={'new-A':'dii','new-B':'juco'})
r=run(d,date,base);assert 0<=r['odds']<=1 and r['wab'] is None
sch={'season':2028,'games':[(t,0) for t in sorted(d['teams']) if t!='2306'][:30]}
r=run(d,date,base,schedule=sch);assert 0<=r['wins']<=30 and np.isfinite(r['wab'])
print('Verified 3000 rotations and both schedule modes')
