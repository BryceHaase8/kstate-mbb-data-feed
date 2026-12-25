"""Export numeric ratings and a historical-schedule probability table."""
import json
from pathlib import Path
import numpy as np
from scipy.special import expit
from scenario import calibration,estimate

d=json.loads(Path('candidate.json').read_text())
impact=json.loads(Path('impact.json').read_text())
assert impact['through']==d['through']
game,bid,profiles=calibration()
pool=sorted(sum(v) for k,v in d['teams'].items() if k!='2306')
grid=np.linspace(-80,80,1601)
values=[]
for slate in profiles:
    q,site=np.array(slate).T
    opp=np.quantile(pool,q)
    def wins(x):
        return expit((x[:,None]-opp)*game.coef_[0,0]+site*game.coef_[0,1]).sum(1)
    wab=wins(grid)-wins(np.array([pool[-51]]))
    values.append(bid.predict_proba(np.c_[wab,np.ones(len(grid))])[:,1])
curve=np.mean(values,axis=0)
assert np.all(np.diff(curve)>=0)
for x in np.linspace(-40,40,41)+.035:
    assert abs(np.interp(x,grid,curve)-estimate(d,x)['odds'])<.0001
d.update(modelSource=impact['model'],oddsTable=curve.round(8).tolist())
for key in ['unranked','ranked']:d.pop(key)
assert len(set(d['players'])&set(impact['players']))>=.95*len(d['players'])
Path('roster-2028.json').write_text(json.dumps(d,allow_nan=False,separators=(',',':'),sort_keys=True))
