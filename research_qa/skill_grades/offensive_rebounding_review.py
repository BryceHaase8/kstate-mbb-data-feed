"""Internal evaluation on later games. One row per credited rebound."""
import numpy as np
import offensive_rebounding_v01 as v


def recovery(data,m,day):
    a = v.window(data,v.FREEZE,day)
    y = a[:,-2]
    games,ix = np.unique(a[:,1],return_inverse=True)
    draws = np.random.default_rng(19).integers(len(games),size=(2000,len(games)))
    losses = {}
    for label,(_,penalty,b) in m['models'].items():
        f = v.features(data,v.FREEZE,penalty,m['base'])
        x = v.shared.design(a,f)
        losses[label] = (y-np.clip(f['mu']+x@b,0,1))**2
    def interval(label):
        diff = np.bincount(ix,weights=losses['full']-losses[label])
        return np.quantile(diff[draws].sum(1)/np.bincount(ix)[draws].sum(1),[.025,.975]).tolist()
    prior = v.score(data,m,v.FREEZE)
    grades = np.array([r['grade'] for r in prior])
    groups = {}
    for label,mask in [('low',grades<45),('middle',(grades>=45)&(grades<65)),('high',grades>=65)]:
        w = mask[a[:,2:7]].sum(axis=1)
        individual = mask[a[y==1,-1]].sum()/w.sum()
        groups[label] = [int(w.sum()),float(individual),float(w@y/w.sum())]
    # Hold team and game fixed, counting each rebound once.
    high = (grades[a[:,2:7]]>=65).any(1)
    teams = np.unique([k.split(':')[1] for k in data[0]],return_inverse=True)[1]
    pairs,si = np.unique(np.c_[ix,teams[a[:,2]]],axis=0,return_inverse=True)
    idx = 2*si+high
    counts = np.bincount(idx,minlength=2*len(pairs)).reshape(-1,2)
    events = np.bincount(idx,weights=y,minlength=2*len(pairs)).reshape(-1,2)
    valid = counts.min(1)>0
    w = counts[valid].prod(1)/counts[valid].sum(1)
    delta = np.diff(events[valid]/counts[valid],axis=1).ravel()
    g = pairs[valid,0]
    top = np.bincount(g,weights=w*delta,minlength=len(games))
    bottom = np.bincount(g,weights=w,minlength=len(games))
    within = [int(valid.sum()),float(top.sum()/bottom.sum()),*np.quantile(
        top[draws].sum(1)/bottom[draws].sum(1),[.025,.975]).tolist()]
    rows = v.score(data,m,day)
    g = [r['grade'] for r in rows]
    return dict(games=len(games),events=len(y),wins=int(y.sum()),groups=groups,within=within,
        loss={k:float(z.mean()) for k,z in losses.items()},vsTeam=interval('team'),vsIndividual=interval('individual'),vsMinutes=interval('minutes'),
        noData=sum(not r['minutes'] and not r['chances'] for r in rows),
        boxOnly=sum(bool(r['minutes']) and not r['chances'] for r in rows),
        highSparse=sum(r['grade']>=90 and r['minutes']<100 for r in rows),
        distribution=np.percentile(g,[0,10,50,90,100]).tolist(),ceiling=g.count(100))


def review(data,m,day,putbacks):
    result = recovery(data,m,day)
    result['oreb'] = result.pop('wins')
    rows = v.score(data,m,day)
    return dict(result,putbackRows=len(putbacks),
                highWithoutTag=sum(r['grade']>=65 and r['key'] not in putbacks for r in rows))
