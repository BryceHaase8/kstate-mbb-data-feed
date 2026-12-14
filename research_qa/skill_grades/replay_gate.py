"""Private dry run. Never publish a mixed-date or incomplete batch."""
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from bayes_review import SKILLS


def merge(keys,columns):
    if len(keys)!=len(set(keys)) or not keys or len(columns)!=len(SKILLS):
        raise ValueError('Roster or column count')
    for col in columns:
        if set(col)!=set(keys) or any(type(g) is not int or not 0<=g<=100 for g in col.values()):
            raise ValueError('Invalid player keys or grades')
    return {k:{name:col[k] for name,col in zip(SKILLS,columns)} for k in sorted(keys)}


def refresh(path,keys,columns,timestamps):
    if set(timestamps)!={'box','shots','lineups','synergy'} or not all(timestamps.values()):
        return 'hold'
    if len(set(timestamps.values()))!=1:
        return 'hold'
    date=timestamps['box']
    previous=json.loads(path.read_bytes()) if path.exists() else None
    if previous and date<previous['through']:
        return 'hold'
    grades=merge(keys,columns)
    payload=json.dumps(dict(through=date,grades=grades),separators=(',',':')).encode()
    if previous and path.read_bytes()==payload:
        return 'unchanged'
    with NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(payload)
    os.replace(tmp.name,path)
    return 'updated'


def test(d,old,new):
    def roster(root):
        records=json.loads((root/'data/roster_2027_advanced.json').read_text())['players']
        return [str(i)+':'+str(t) for i,_,t,*_ in records]
    keys=roster(old)
    assert len(keys)==len(roster(new))==5587 and set(keys)==set(roster(new))
    pairs=[json.loads((d/f'grade{i}.json').read_text()) for i in range(1,17)]
    defense=json.loads((d/'defense.json').read_text())
    events=json.loads((d.parent/'events.json').read_text())
    for i in range(4):
        pair=[{k:v[t][i] for k,v in defense.items()} for t in range(2)]
        assert pair[0]=={k:r[i][0] for k,r in events.items()}
        pairs.append(pair)
    first,second=map(list,zip(*pairs))
    baseline=merge(keys,first)
    latest=merge(keys,second)
    changes=[sum(a[k]!=b[k] for k in keys) for a,b in pairs]
    assert all(changes)
    print('Changes',dict(zip(SKILLS,changes)),sum(changes))
    print('Players changed',sum(baseline[k]!=latest[k] for k in keys))
    # Use simulated delivery dates for the gate, independent of source cutoff labels.
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'state.json'
        dates=dict.fromkeys(['box','shots','lineups','synergy'],'2026-12-12')
        path.write_text(json.dumps(dict(through='2026-12-10',grades=baseline)))
        saved=path.read_bytes()
        for src in dates:
            for value in [None,'2026-12-10','2026-12-13']:
                assert refresh(path,keys,second,dict(dates,**{src:value}))=='hold'
                assert saved==path.read_bytes()
        for error in ['duplicate','lost','extra','null','range','bool','column']:
            cols=second.copy()
            ids=keys.copy()
            col=cols[0]=cols[0].copy()
            if error=='duplicate': ids.append(keys[0])
            elif error=='lost': col.pop(keys[0])
            elif error=='extra': col['wrong:team']=55
            elif error=='column': cols.pop()
            else: col[keys[0]]={'null':None,'range':101,'bool':True}[error]
            try: refresh(path,ids,cols,dates)
            except ValueError: pass
            else: raise AssertionError(error)
            assert saved==path.read_bytes()
        assert refresh(path,keys,second,dates)=='updated'
        assert json.loads(path.read_bytes())['grades']==latest
        assert refresh(path,keys[::-1],second,dates)=='unchanged'
        assert refresh(path,keys,first,dict.fromkeys(dates,'2026-12-10'))=='hold'
        print('Gate tests passed')
    return latest


if __name__=='__main__':
    d,old,new=map(Path,sys.argv[1:])
    latest=test(d,old,new)
    if os.environ.get("WRITE_PRIVATE_FIXTURE")=="1":
        with NamedTemporaryFile(dir=d,delete=False) as tmp:
            tmp.write(json.dumps(latest,separators=(",",":")).encode())
        os.replace(tmp.name,d/"grades.private.json")
