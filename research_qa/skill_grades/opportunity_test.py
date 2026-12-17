"""Deterministic regression tests using synthetic exposures."""
import numpy as np
from opportunity import propose
from opportunity_preview import SHORTLIST
g=np.full((30,20),80)
a=np.zeros((30,20,2))
a[:,:,1]=40
a[:,[1,5,6,7,11],1]=600
a[:,[1,5,6,7,11,18,19],0]=30
a[0]=0
a[1:3,6,0]=0
a[1,[1,5,6,11],1]=15
a[2,12,1]=1
a[3,12,1]=0
a[4,5,1]=100
a[4,6,0]=0
a[5,15,1]=1
g[5,15]=20
a[6,13,1]=1
a[6,10,1]=1
out=propose(g,a,np.zeros_like(a),g[:,0])
assert np.array_equal(out[0],g[0])
assert out[2,6]<out[1,6]<=80
assert out[2,12]<out[3,12]==80
assert out[4,6]==80 and 20<out[5,15]<=50
assert out[6,13]<80 and out[6,10]<80
assert np.array_equal(out,propose(g,a,np.zeros_like(a),g[:,0]))
assert len(SHORTLIST)==5
print('PASS sparse minutes, missing feeds, protected assignments, repeatability')
