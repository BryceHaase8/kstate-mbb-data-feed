"""Offensive rebounding on individual rebound decisions, with private box fallback."""
from collections import Counter
import numpy as np
from scipy.optimize import nnls
from scipy.stats import beta as beta_dist
import rim_defense_data as source
import rim_defense_v01 as shared

DEV, FREEZE = shared.DEV, shared.FREEZE


def reconcile(data):
    keys,names,logs,events,qa = data
    games = set(events[:,1])
    observed = Counter(map(tuple,events[events[:,-2]==1][:,[1,-1]]))
    box = {(int(g),int(i)):int(o) for _,i,_,o,g in logs if g in games}
    bad = {k[0] for k in box.keys()|observed.keys() if box.get(k,0)!=observed[k]}
    keep = ~np.isin(events[:,1],list(bad))
    return keys,names,logs,events[keep],dict(qa,box_mismatch=len(bad),retained=len(games-bad))


def load(root):
    return reconcile(source.load(root,boards=True))


def totals(data,day):
    keys,_,l,e,_ = data
    l,e = l[l[:,0]<=day],e[e[:,0]<=day]
    def count(i,w=None):
        return np.bincount(i.astype(int),weights=w,minlength=len(keys))
    extra = l[~np.isin(l[:,4],np.unique(e[:,1]))]
    return dict(chances=count(e[:,2:7].ravel()),wins=count(e[e[:,-2]==1,-1]),
                extraMin=count(extra[:,1],extra[:,2]),extraWins=count(extra[:,1],extra[:,3]),
                minutes=count(l[:,1],l[:,2]),boards=count(l[:,1],l[:,3]))


def prior(t):
    # Beta-binomial moments on verified chances, with an exposure-weighted mean.
    n,y = t['chances'],t['wins']
    mu = y.sum()/n.sum()
    variance = (((y-mu*n)**2).sum()-n.sum()*mu*(1-mu))/(n@(n-1))
    assert 0<variance<mu*(1-mu)
    return dict(mu=mu,strength=mu*(1-mu)/variance-1,
                pace=n.sum()/(t['minutes']-t['extraMin']).sum())


def centered(t,base):
    mu,k,pace = base['mu'],base['strength'],base['pace']
    # Outside verified games use estimated opportunities. Never count a board twice.
    n = t['chances']+np.maximum(t['extraWins'],pace*t['extraMin'])
    y = t['wins']+t['extraWins']
    return (y-mu*n)/(n+k)


def features(data,day,penalty,base):
    f = shared.lineup_features(data,day,'oreb',penalty)
    t = totals(data,day)
    mu,k,pace = base['mu'],base['strength'],base['pace']
    rate = centered(t,base)
    box = np.maximum(t['boards'],pace*t['minutes'])
    per_min = (t['boards']-mu*box)/(box+k)
    f.update(t,players=np.column_stack((rate,f['defense'],per_min)))
    return f


def window(data,start,end):
    e = data[3]
    return e[(e[:,0]>start)&(e[:,0]<=end)]


def fit(data):
    base = prior(totals(data,DEV))
    a = window(data,DEV,FREEZE)
    models = {}
    for penalty in (100,400,1600):
        f = features(data,DEV,penalty,base)
        x = shared.design(a,f)
        # Shared design receives the rebounding offense first, opposing five second.
        for name,cols in [('full',[0,1,3,4,5]),('individual',[0,3,4,5]),
                          ('minutes',[2,3,4,5]),('team',[3,4,5])]:
            beta = np.zeros(6)
            beta[cols] = nnls(x[:,cols],a[:,-2]-f['mu'])[0]
            err = np.mean((a[:,-2]-f['mu']-x@beta)**2)
            if name not in models or err<models[name][0]:
                models[name] = (err,penalty,beta)
    m = dict(base=base,models=models)
    # Anchor to the estimated population of underlying rates, not noisy early leaders.
    mu,k = base['mu'],base['strength']
    q = beta_dist.ppf([.005,.05,.25,.50,.75,.90,.97,.995],mu*k,(1-mu)*k)-mu
    q[3] = 0
    assert np.all(np.diff(q)>0)
    m['knots'] = np.r_[2*q[0]-q[1],q,2*q[-1]-q[-2]]
    return m


def estimate(data,m,day):
    f = totals(data,day)
    return f,centered(f,m['base'])


def score(data,m,day):
    f,v = estimate(data,m,day)
    g = np.rint(np.interp(v,m['knots'],[0,1,20,40,55,70,85,95,99,100])).astype(int)
    return [dict(key=key,grade=int(g[i]),chances=int(f['chances'][i]),wins=int(f['wins'][i]),
                 minutes=float(f['minutes'][i]),boards=int(f['boards'][i]),effect=float(v[i]))
            for i,key in enumerate(data[0])]


def staff_grades(rows):
    return {r['key']:r['grade'] for r in rows}
