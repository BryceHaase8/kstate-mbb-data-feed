"""Private replay of the four ESPN lineup grades with fixed fits."""
from pathlib import Path
import sys, json, importlib


def replay(old,new):
    out={}
    for name in ('rim_defense','disruption','offensive_rebounding','defensive_rebounding'):
        model=importlib.import_module(name+'_v01')
        data=model.load(old)
        frozen=model.fit(data)
        def score(source,day):
            rows=model.score(source,frozen,day)
            result={r['key']:int(r['grade']) for r in rows}
            assert len(result)==len(rows)==5587
            return result
        first=score(data,20261211)
        latest=model.load(new)
        second=score(latest,20261212)
        assert first.keys()==second.keys() and second==score(latest,20261212)
        for key in first:
            out.setdefault(key,[[],[]])[0].append(first[key])
            out[key][1].append(second[key])
    return out


if __name__=='__main__':
    old,new,dest=map(Path,sys.argv[1:])
    result=replay(old,new)
    with dest.open('w') as f:
        json.dump(result,f)
