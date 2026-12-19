"""Offline V5.1 replay. Each snapshot directory contains nil.json and public/portal_game_logs_2027."""
from nil_v51 import features, fit, balance, gain
from nil_pilot import load, games, box, pd, np, Path, sys, GroupKFold
from scipy.stats import rankdata, zscore

def prepare(past, v):
    base = list(box([[0]*25],1)) + ['strength','schedule']
    cols = base + ['prior_'+k for k in base]
    ref = features(past,2026,'2025-12-12')[0]
    ref = ref[ref.index.isin(v)].join(features(past,2025,'2025-05-01')[0].add_prefix('prior_'))
    ref['target'] = np.log(ref.index.map(v).astype(float))
    return ref, features(past,2026,'2026-05-01')[0].add_prefix('prior_'), cols

def bounded(x):
    """Project active adjustments to whole dollars with a zero sum in each band."""
    result = x.stock.copy()
    for _,g in x[x.active].groupby('band'):
        base = np.rint(np.exp(g.stock)).astype('int64')
        cap = np.minimum(base//10,100000)
        diff = np.exp(g.balanced)-base
        lo,hi = -1.,1.
        for _ in range(60):
            mid = (lo+hi)/2
            delta = (diff-mid*base).clip(-cap,cap)
            if delta.sum()>0:lo=mid
            else:hi=mid
        whole = np.floor(delta).astype('int64')
        remainder = -int(whole.sum())
        candidates = (delta-whole)[whole<cap].sort_index().nlargest(remainder)
        whole.loc[candidates.index] += 1
        assert whole.sum()==0 and (whole.abs()<=cap).all()
        result.loc[g.index] = np.log(base+whole)
    return result

def predict(d, v, ref, prior, cols):
    folder = d/'public/portal_game_logs_2027'
    day = load(folder/'manifest.json')['latestGameDate']
    data = load(d/'nil.json')
    published = data['factualGeneratedAt'][:10]
    assert day <= published
    x = features(folder,2027,day)[0]
    p = data['byESPNId']
    x = x.loc[[i for i in x.index if i in v and p.get(i,{}).get('preseason')==v[i] and p[i].get('value')]].join(prior)
    x['stock'] = np.log([p[i]['value'] for i in x.index])
    x['opening'] = np.log(x.index.map(v).astype(float))
    x['active'] = [p[i]['status']=='UPDATED' for i in x.index]
    x['band'] = np.select([x.mpg<10,x.mpg<20],['limited','bench'],default='regular')
    raw = pd.Series(index=x.index,dtype=float)
    for _,te in GroupKFold(5).split(x,groups=x.team):
        held = x.iloc[te]
        raw.loc[held.index] = fit(ref[~ref.index.isin(held.index)],held,cols,'target')
    x['balanced'] = balance(x,raw)
    x['freeze'] = x.balanced.where(~(x.active & (x.mpg<10)),x.opening)
    # Stable folds keep unrelated roster changes from reshuffling player fits.
    for fold in range(5):
        held = x[x.index.astype(int)%5 == fold]
        tr = ref[ref.index.astype(int)%5 != fold]
        assert held.index.intersection(tr.index).empty
        if len(held):raw.loc[held.index] = fit(tr,held,cols,'target')
    x['bounded'] = bounded(x.assign(balanced=balance(x,raw)))
    assert x.index.is_unique
    print('issued',published,len(x),'active',x.active.sum())
    for name in ['balanced','freeze','bounded']:
        assert np.isfinite(x[name]).all() and (x[name][~x.active]==x.stock[~x.active]).all()
        shift = np.exp(x[name])-np.exp(x.stock)
        print(name,'net $, abs p50/95/max, changes >20%',round(shift.sum()),
              np.round(abs(shift).quantile([.5,.95,1]).values),sum(abs(np.exp(x[name]-x.stock)-1)>.2))
    return published,x

def score(x,folder,start,end):
    future,ft = games(folder,start,end)
    b = x[x.team.isin(ft)].copy()
    if b.empty:
        print('pending',start,end)
        return
    targets = pd.DataFrame([box(future[i,t],len(ft[t])) for i,t in b.team.items()],index=b.index)
    for label,g in [('all',b),('under10',b[b.mpg<10]),('activeLow',b[(b.mpg<10)&b.active]),('10plus',b[b.mpg>=10])]:
        if len(g)<10:continue
        for k in ['production','mpg']:
            y = zscore(rankdata(targets.loc[g.index,k]))
            r = {c:y*zscore(rankdata(g[c])) for c in ['opening','stock','balanced','freeze','bounded']}
            print(label,len(g),k,np.round([a.mean() for a in r.values()],4),
                  'balanced-stock',gain(g,r['balanced'],r['stock']),
                  'freeze-balanced',gain(g,r['freeze'],r['balanced']), 'bounded-stock',gain(g,r['bounded'],r['stock']))

if __name__=='__main__':
    past,stock,outcomes,*snapshots = map(Path,sys.argv[1:])
    v = load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    assert len(v)==3052
    model = prepare(past,v)
    last = load(outcomes/'manifest.json')['latestGameDate']
    prev = None
    for d in snapshots:
        start,x = predict(d,v,*model)
        if prev is not None:
            same = x.join(prev.add_prefix('old_'),how='inner')
            same = same[(same.minutes==same.old_minutes)&same.active&same.old_active&(same.stock==same.old_stock)]
            if len(same):
                print('stable minutes/stock',len(same),np.round(abs(np.exp(same.bounded)-np.exp(same.old_bounded)).quantile([.5,.95,1]).values))
        prev = x
        end = (pd.Timestamp(start)+pd.Timedelta(days=5)).date().isoformat()
        if last>=end:score(x,outcomes,start,end)
        else:print('pending through',end)
