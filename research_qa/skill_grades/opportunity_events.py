import importlib,json,sys
import numpy as np

def counts(root,after=0):
    result={}
    for j,name in enumerate(('rim_defense','disruption','offensive_rebounding','defensive_rebounding')):
        keys,_,_,e,_=importlib.import_module(name+'_v01').load(root)
        e=e[e[:,0]>int(after)]
        n=np.bincount(e[:,2:7].ravel(),minlength=len(keys))
        y=np.bincount(e[e[:,-2]==1,-1],minlength=len(keys)) if j>=2 else np.zeros(len(keys))
        if j<2:
            keep=(e[:,-2]*e[:,-1]==0) if j==0 else (e[:,-2]==1)
            y=np.bincount(e[keep,2:7].ravel(),minlength=len(keys))
        for i,k in enumerate(keys):
            result.setdefault(k,[]).append([int(y[i]),int(n[i])])
    return result
if __name__=='__main__':
    json.dump(counts(*sys.argv[1:]),sys.stdout)
