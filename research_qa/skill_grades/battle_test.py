"""Run against a local archive produced by battle_data.py."""
import sys,pickle
import numpy as np
from battle_data import metrics
from battle_fit import features

# Equal TS with different attempt counts. The entire score gap belongs to TSA.
a,pace,y=metrics(np.array([[80,80,0,10,5],[70,70,0,5,10]]))
assert y[0]==0 and np.isclose(y[1],1000/75)
t=np.array([[76,58,20,10,12],[69,58,20,9,8]])
assert metrics(t)[2][1]==0
assert np.allclose(metrics(t)[2],-metrics(t[::-1])[2])
keys,logs,games=pickle.load(open(sys.argv[1],'rb'))
assert len(set(keys))==len(keys)
assert len(set(g[1] for g in games))==len(games)
for day,gid,sides,home,box,ids,w,z,y,pace,attempts in games:
    assert all(len(set(row))==10 for row in ids)
    assert np.allclose(z.sum(0),y)
    assert np.allclose(attempts.sum(0),metrics(box)[0])
    assert np.isclose(w.sum(),1) and np.all(w>=0)
    assert np.allclose(metrics(box[::-1])[2],-y)
    assert np.isclose((.5*w+.5*attempts.sum(1)/attempts.sum()).sum(),1)
h=np.zeros((len(keys),11))
assert np.allclose(features(20261207,logs,h),features(20261207,logs[logs[:,0]<=20261207],h))
print('PASS',len(games),'games,',sum(len(g[5]) for g in games),'matchups, score, sign, exposure and cutoff')
