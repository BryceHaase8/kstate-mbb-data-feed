"""Defensive disruption. Only staff_grades is intended for the grade display."""
import numpy as np
from scipy.optimize import lsq_linear
import rim_defense_v01 as shared
from rim_defense_data import load as archive

DEV, FREEZE = shared.DEV, shared.FREEZE


def load(root):
    return archive(root,disruption=True)


def totals(data,day,start=0):
    logs = data[2]
    l = logs[(logs[:,0]>start)&(logs[:,0]<=day)]
    return tuple(np.bincount(l[:,1].astype(int),l[:,j],minlength=len(data[0])) for j in (2,3,4))


def prior(minutes,count):
    # Gamma-Poisson moments. Remove counting noise from exposure-centered residuals.
    mu = count.sum()/minutes.sum()
    variance = np.sum((count-mu*minutes)**2-count)/(minutes@minutes)
    return mu,mu/variance if variance>0 else np.inf


def features(data,day,penalty,priors):
    f = shared.lineup_features(data,day,'turnover',penalty)
    minutes,steals,fouls = totals(data,day)
    rates = [40*(n-mu*minutes)/(minutes+k) for n,(mu,k) in zip((steals,fouls),priors)]
    f.update(minutes=minutes,steals=steals,fouls=fouls,players=np.column_stack([f['defense'],*rates]))
    return f


def window(data,start,end):
    a = data[3]
    a = a[(a[:,0]>start)&(a[:,0]<=end)]
    return a,a[:,-2]


def fit(data):
    mins,stl,pf = totals(data,DEV)
    priors = [prior(mins,c) for c in (stl,pf)]
    a,y = window(data,DEV,FREEZE)
    models = {}
    for penalty in (100,400,1600):
        f = features(data,DEV,penalty,priors)
        x = shared.design(a,f)
        for label,cols in [('full',[0,1,2,3,4,5]),('team',[3,4,5]),('steals',[1,3,4,5]),('lineup',[0,3,4,5])]:
            # Defense and steals can help, foul propensity can only hurt.
            signed = x[:,cols].copy()
            if 2 in cols:
                signed[:,cols.index(2)] *= -1
            beta = np.zeros(6)
            beta[cols] = lsq_linear(signed,y-f['mu'],bounds=(0,np.inf)).x
            beta[2] *= -1
            loss = np.mean((f['mu']+x@beta-y)**2)
            if label not in models or loss<models[label][0]:
                models[label] = (loss,penalty,beta)
    m = dict(priors=priors,models=models)
    f,effects = estimate(data,m,FREEZE)
    ref = effects[(f['minutes']>=100)&(f['exposure']>=100)]
    q = np.quantile(ref,[.005,.05,.25,.5,.75,.9,.97,.995])
    q[3] = 0
    assert len(ref)>100 and np.all(np.diff(q)>0)
    m['knots'] = np.r_[2*q[0]-q[1],q,2*q[-1]-q[-2]]
    return m


def estimate(data,m,day):
    _,penalty,beta = m['models']['full']
    f = features(data,day,penalty,m['priors'])
    return f,f['players']@beta[:3]


def score(data,m,day):
    f,v = estimate(data,m,day)
    g = np.rint(np.interp(v,m['knots'],[0,1,20,40,55,70,85,95,99,100])).astype(int)
    return [dict(key=key,grade=int(g[i]),minutes=float(f['minutes'][i]),steals=int(f['steals'][i]),
                 pf=int(f['fouls'][i]),events=int(f['exposure'][i]),effect=float(v[i]))
            for i,key in enumerate(data[0])]


def staff_grades(rows):
    return {r['key']:r['grade'] for r in rows}
