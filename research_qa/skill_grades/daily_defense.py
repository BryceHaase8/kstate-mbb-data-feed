"""Fit once per baseline, score the full updated ESPN lineup archive."""
import importlib,json,sys
from pathlib import Path

def score(old,new,day):
    result={}
    for name in ('rim_defense','disruption','offensive_rebounding','defensive_rebounding'):
        model=importlib.import_module(name+'_v01')
        fit=model.fit(model.load(old))
        data=model.load(new)
        rows=model.score(data,fit,day)
        assert len(rows)==len(set(r['key'] for r in rows))==len(data[0])
        for r in rows:
            result.setdefault(r['key'],[]).append(int(r['grade']))
    return result

if __name__=='__main__':
    old,new,day,dest=sys.argv[1:]
    Path(dest).write_text(json.dumps(score(old,new,int(day.replace('-','')))))
