import json,sys,math,datetime,re
from pathlib import Path
p=Path(sys.argv[1])
d=json.loads(p.read_text())
assert set(d)==set("avg model offset players scale schema season teams through modelSource oddsTable".split())
assert (d['schema'],d['model'],d['season'],d['modelSource'])==(1,'roster-v2-rc1',2028,'current-v4-rc2')
assert 0.25<d['scale']<4 and 80<d['avg']<140
assert len(d['teams'])==365 and '2306' in d['teams'] and len(d['players'])>=3500
assert all(re.fullmatch('[0-9]+:[0-9]+',k) for k in d['players'])
assert all(k.isdigit() for k in d['teams'])
for v in [d['offset'],*d['teams'].values(),*d['players'].values()]:
    assert len(v)==2 and all(math.isfinite(x) and abs(x)<100 for x in v)
a=d['oddsTable']
assert len(a)==1601 and all(0<=x<=y<=1 for x,y in zip(a,a[1:]))
day=datetime.date.fromisoformat(d['through'])
i=json.loads(Path('impact.json').read_text())
assert i['model']==d['modelSource'] and i['through']==d['through'] and i['season']==2027
assert len(set(d['players'])&set(i['players']))>=.95*len(d['players'])
prior=Path('roster-2028.json')
if prior.exists():
    old=json.loads(prior.read_text())
    assert old['through']<=day.isoformat() and len(d['players'])>=.95*len(old['players'])
print(day,len(d['players']),len(d['teams']))
