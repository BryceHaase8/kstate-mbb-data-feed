"""Generate private 17–20 inputs with the original reconciliation rules."""
import importlib
import json
import sys
import numpy as np


def export(old, new):
    output = {}
    for j, skill in enumerate(['rim_defense','disruption','offensive_rebounding','defensive_rebounding']):
        model = importlib.import_module(skill+'_v01')
        data = model.load(old)
        rows = model.score(data, model.fit(data), 20261211)
        for r in rows:
            output.setdefault(r['key'], []).append([int(r['grade'])])
        for snapshot, lo, hi in [(data,0,20261125),(data,20261125,20261211),
                                 (model.load(new),20261211,20261212)]:
            keys, _, _, events, _ = snapshot
            a = events[(events[:,0]>lo)&(events[:,0]<=hi)]
            def count(ids):
                return np.bincount(ids,minlength=len(keys))
            n = count(a[:,2:7].ravel())
            if j>=2:
                y = count(a[a[:,-2]==1,-1])
            elif j==0:
                y = count(a[(a[:,-2]*a[:,-1])==0,2:7].ravel())
            else:
                y = count(a[a[:,-2]==1,2:7].ravel())
            assert np.all(y<=n)
            for i,key in enumerate(keys):
                if key in output:
                    output[key][j].append([int(y[i]),int(n[i])])
    return output


if __name__=='__main__':
    json.dump(export(*sys.argv[1:]),sys.stdout)
