"""Internal temporal validation, including game-level resampling."""
import numpy as np
import disruption_v01 as d


def review(data,m,day):
    a,y = d.window(data,d.FREEZE,day)
    games,ix = np.unique(a[:,1],return_inverse=True)
    draws = np.random.default_rng(18).integers(len(games),size=(2000,len(games)))
    losses = {}
    for label,(_,penalty,b) in m['models'].items():
        f = d.features(data,d.FREEZE,penalty,m['priors'])
        losses[label] = (y-np.clip(f['mu']+d.shared.design(a,f)@b,0,1))**2
    def interval(ref):
        diff = np.bincount(ix,weights=losses['full']-losses[ref])
        return np.quantile(diff[draws].sum(1)/np.bincount(ix)[draws].sum(1),[.025,.975]).tolist()
    prior = d.score(data,m,d.FREEZE)
    grades = np.array([r['grade'] for r in prior])
    mins,stl,pf = d.totals(data,day,d.FREEZE)
    groups = {}
    for label,mask in [('low',grades<45),('middle',(grades>=45)&(grades<65)),('high',grades>=65)]:
        w = mask[a[:,2:7]].sum(axis=1)
        groups[label] = [float(w@y/w.sum()),float(40*stl[mask].sum()/mins[mask].sum()),
                         float(40*pf[mask].sum()/mins[mask].sum())]
    # Compare lineups within team-game, weighting by harmonic exposure.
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
    rows = d.score(data,m,day)
    return dict(games=len(games),events=len(y),tov=int(y.sum()),groups=groups,within=within,
        loss={k:float(v.mean()) for k,v in losses.items()},vsTeam=interval('team'),vsSteals=interval('steals'),
        noData=sum(not r['minutes'] and not r['events'] for r in rows),
        boxOnly=sum(bool(r['minutes']) and not r['events'] for r in rows),
        highSparse=sum(r['grade']>=90 and (r['minutes']<100 or r['events']<100) for r in rows),
        ceiling=sum(r['grade']==100 for r in rows))
