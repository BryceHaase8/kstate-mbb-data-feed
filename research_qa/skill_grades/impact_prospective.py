"""Private, immutable Dec 23 comparison. Never re-estimate from evaluation data."""
import hashlib,json,sys
from pathlib import Path
from impact_current import np,pd,role_change,verified,design

CUTOFF='2026-12-23'
HASH='64bed5339340f997d19d96ea7f2625c80bc70c2f2eea45d381942a5f492dbe49'


def freeze(root,target):
    docs=[json.loads((root/name).read_text()) for name in ['impact-current.json','impact-current-rc2.json']]
    for i,d in enumerate(docs,1):
        if d['through']!=CUTOFF or d['model']!=f'current-v4-rc{i}':
            raise ValueError('Wrong snapshot')
    keys=sorted(docs[0]['players'])
    ids=[k.split(':')[0] for k in keys]
    if keys!=sorted(docs[1]['players']) or len(set(ids))!=len(ids):
        raise ValueError('Player mismatch')
    h=pd.read_json(root/'history00.json',dtype={'id':str}).set_index('id').loc[ids]
    v=h.val.values/2
    models={'v3':np.stack([v,v]).tolist()}
    for i,d in enumerate(docs,1):
        models[f'rc{i}']=np.array([d['players'][k][:2] for k in keys]).T.tolist()
    raw=json.dumps(dict(keys=keys,models=models,affected=(role_change(h)!=0).tolist()),
                   allow_nan=False,separators=(',',':')).encode()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=HASH:
        raise ValueError(digest)
    with target.open('xb') as out:
        target.chmod(0o600)
        out.write(raw)


def sample(data):
    games=data[data.date>CUTOFF].sort_values(['date','gameId'])
    return games[games.gameId.isin(games.gameId.unique()[:400])]


def score(data,ids,models,affected):
    a,b,y,w=design(data,ids)
    rows={'null':w*y*y}
    for key,(o,d) in models.items():
        pred=a@o-b@d
        rows[key]=w*pred*(2*y-pred)
    s=pd.DataFrame(rows).groupby(data.gameId.values).sum()
    touched=data.o.map(affected.isdisjoint)&data.d.map(affected.isdisjoint)
    return s,s.loc[data.gameId[~touched].unique()]


def evaluate(root,target):
    raw=target.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASH:
        raise ValueError('Changed forecast')
    doc=json.loads(raw)
    ids=pd.Index([k.split(':')[0] for k in doc['keys']])
    data=sample(verified(root))
    print('Frozen',len(ids),'affected',sum(doc['affected']),'verified games',data.gameId.nunique())
    if data.gameId.nunique()<400:
        return
    for s in score(data,ids,doc['models'],set(ids[doc['affected']])):
        if s.empty:
            continue
        ix=np.random.default_rng(42).integers(len(s),size=(3000,len(s)))
        diff=(s.rc2-s.rc1).values[ix].sum(1)
        print(len(s),100*s.sum()/s.null.sum(),np.quantile(100*diff/s.null.values[ix].sum(1),[.025,.975]))


if __name__=='__main__':
    {'freeze':freeze,'evaluate':evaluate}[sys.argv[1]](*map(Path,sys.argv[2:]))
