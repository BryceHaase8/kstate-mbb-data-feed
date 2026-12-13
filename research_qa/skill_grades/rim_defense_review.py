"""Compare frozen forecasts on later games. Aggregate diagnostics only."""
from collections import Counter
import numpy as np
from scipy.optimize import lsq_linear
import rim_defense_v01 as v


def compare(data,m,k,day):
    penalty,b = m[k]
    f = v.features(data,v.DEV,k,penalty)
    dev,y = v.window(data,v.DEV,v.FREEZE,k)
    x = v.design(dev,f)
    models = {'full':b}
    for name,cols in [('team',[3,4,5]),('blocks',[1,3,4,5]),('lineup',[0,3,4,5])]:
        lo = [-np.inf if j==1 else 0 for j in cols]
        coef = np.zeros(6)
        coef[cols] = lsq_linear(x[:,cols],y-f['mu'],bounds=(lo,np.inf)).x
        models[name] = coef
    later,y = v.window(data,v.FREEZE,day,k)
    f = v.features(data,v.FREEZE,k,penalty)
    x = v.design(later,f)
    losses = {key:(np.clip(f['mu']+x@coef,0,1)-y)**2 for key,coef in models.items()}
    gids,ix = np.unique(later[:,1],return_inverse=True)
    def interval(ref):
        # Resample whole games, so shared shots never count as independent players.
        total = np.bincount(ix,weights=losses['full']-losses[ref])
        n = np.bincount(ix)
        s = np.random.default_rng(17).integers(len(gids),size=(2000,len(gids)))
        return np.quantile(total[s].sum(1)/n[s].sum(1),[.025,.975]).tolist()
    return dict(games=len(gids),shots=len(y),brier={k:float(z.mean()) for k,z in losses.items()},
                vsTeam=interval('team'),vsBlocks=interval('blocks'))


def review(data,m,day,context):
    a,_ = v.window(data,v.FREEZE,day,'attempt')
    prior = v.score(data,m,v.FREEZE)
    grades = np.array([p['grade'] for p in prior])
    rows = v.score(data,m,day)
    bands = {}
    for name,mask in [('low',grades<45),('middle',(grades>=45)&(grades<65)),('high',grades>=65)]:
        # Player exposures within a band can share shots, descriptive only.
        w = mask[a[:,2:7]].sum(axis=1)
        rim,made = w@a[:,-2:]
        bands[name] = [int(w.sum()),float(rim/w.sum()),float(made/rim),float(made/w.sum())]
    # Within team-game, compare shots with vs without a player in the high band.
    # Exclude strata without both types of exposure. One shot counts only once.
    high = (grades[a[:,2:7]]>=65).any(axis=1).astype(int)
    teams = np.unique([k.split(':')[1] for k in data[0]],return_inverse=True)[1]
    games,gi = np.unique(a[:,1],return_inverse=True)
    strata,si = np.unique(np.c_[gi,teams[a[:,2]]],axis=0,return_inverse=True)
    def matched(events,eligible):
        idx = (2*si+high)[eligible]
        n = np.bincount(idx,minlength=2*len(strata)).reshape(-1,2)
        y = np.bincount(idx,weights=events[eligible],minlength=2*len(strata)).reshape(-1,2)
        valid = n.min(axis=1)>0
        w = n[valid].prod(axis=1)/n[valid].sum(axis=1)
        diff = np.diff(y[valid]/n[valid],axis=1).ravel()
        game = strata[valid,0]
        top = np.bincount(game,weights=w*diff,minlength=len(games))
        bottom = np.bincount(game,weights=w,minlength=len(games))
        draws = np.random.default_rng(170).integers(len(games),size=(2000,len(games)))
        ci = np.quantile(top[draws].sum(1)/bottom[draws].sum(1),[.025,.975])
        return [int(valid.sum()),float(top.sum()/bottom.sum()),*ci.tolist()]
    allshots = np.ones(len(a),dtype=bool)
    within = dict(attempt=matched(a[:,-2],allshots),finish=matched(a[:,-1],a[:,-2]==1),
                  madePerFGA=matched(a[:,-1],allshots))
    external = {}
    for role in ('drive','big'):
        result = []
        for high in (False,True):
            group = [context[p['key']].get(role) for p in rows if p['evidence']=='observed' and
                     (p['grade']>=65 if high else p['grade']<45)]
            valid = [r for r in group if r and r['rim'] is not None]
            subset = [r for r in valid if r['rimPPC'] is not None and r['rim']>0]
            result.append((len(valid),sum(r['rim']*r['n'] for r in valid)/sum(r['n'] for r in valid),
                           sum(r['rimPPC']*r['rim']*r['n'] for r in subset)/sum(r['rim']*r['n'] for r in subset)))
        external[role] = result
    g = np.array([p['grade'] for p in rows])
    return dict(qa=data[4],attempt=compare(data,m,'attempt',day),finish=compare(data,m,'finish',day),
                bands=bands,within=within,context=external,coverage=dict(Counter(p['evidence'] for p in rows)),
                distribution=np.percentile(g,[0,10,50,90,100]).tolist(),ceiling=int(sum(g==100)),
                highLimited=sum(p['grade']>=90 and p['evidence']!='observed' for p in rows))
