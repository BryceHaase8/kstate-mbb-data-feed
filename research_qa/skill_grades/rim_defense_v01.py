"""Research grade 17. Freeze fit() and use score() for subsequent full snapshots."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import lsqr
from scipy.optimize import lsq_linear
from rim_defense_data import load

DEV, FREEZE = 20261120, 20261130


def lineup_features(data, day, outcome, penalty):
    keys,names,logs,shots,_ = data
    n = len(keys)
    team = np.unique([k.split(':')[1] for k in keys],return_inverse=True)[1]
    nt = max(team)+1
    a = shots[shots[:,0]<=day]
    if outcome=='finish':
        a = a[a[:,-2]==1]
    assert outcome in ('attempt','finish','turnover','oreb')
    y = a[:,-1 if outcome=='finish' else -2]
    defense,attack = a[:,2:7],a[:,7:12]
    # Separate offense, defense, scheme and opponent team terms. No raw on/off.
    idx = np.column_stack((defense,attack+n,2*n+team[defense[:,0]],2*n+nt+team[attack[:,0]]))
    x = csr_matrix((np.ones(idx.size),idx.ravel(),np.arange(0,idx.size+1,12)),shape=(len(y),2*n+2*nt))
    result = lsqr(x,y-y.mean(),damp=np.sqrt(penalty),atol=1e-7,btol=1e-7,iter_lim=300)
    assert result[1] in (1,2)
    b = result[0]
    return dict(mu=y.mean(),exposure=np.bincount(defense.ravel(),minlength=n),defense=b[:n],
                attack=b[n:2*n],teams=b[2*n:2*n+nt][team],opponents=b[2*n+nt:][team])


def features(data, day, outcome, penalty):
    f = lineup_features(data,day,outcome,penalty)
    n,logs = len(data[0]),data[2]
    l = logs[logs[:,0]<=day]
    minutes,blocks,fouls = (np.bincount(l[:,1].astype(int),l[:,j],minlength=n) for j in (2,3,4))
    def rate(total):
        return 40*(total-minutes*total.sum()/minutes.sum())/(minutes+100)
    return dict(**f,minutes=minutes,blocks=blocks,fouls=fouls,
                players=np.column_stack((f['defense'],rate(blocks),rate(fouls))))


def design(a,f):
    d,o = a[:,2:7],a[:,7:12]
    return np.column_stack((f['players'][d].sum(axis=1),f['attack'][o].sum(axis=1),
                            f['teams'][d[:,0]],f['opponents'][o[:,0]]))


def window(data,start,end,outcome):
    a = data[3]
    a = a[(a[:,0]>start)&(a[:,0]<=end)]
    if outcome=='finish':
        a = a[a[:,-2]==1]
    return a,a[:,-2 if outcome=='attempt' else -1]


def fit(data):
    m = {}
    for outcome in ('attempt','finish'):
        a,y = window(data,DEV,FREEZE,outcome)
        trials = []
        for penalty in (100,400,1600):
            f = features(data,DEV,outcome,penalty)
            x = design(a,f)
            # Calibrate correlated lineup and box signals jointly on later games.
            # No reward for fouling or penalty for blocking. Fit context separately.
            b = lsq_linear(x,y-f['mu'],bounds=([0,-np.inf,0,0,0,0],np.inf)).x
            trials.append((np.mean((f['mu']+x@b-y)**2),penalty,b))
        _,penalty,b = min(trials,key=lambda t:t[0])
        m[outcome] = (penalty,b)
    f = estimate(data,m,FREEZE)
    ref = f['value'][(f['minutes']>=100)&(f['exposure']>=100)]
    assert len(ref)>100 and np.std(ref)>0
    # Map zero estimated prevention to neutral. Use fixed development spread.
    knots = np.quantile(ref,[.005,.05,.25,.5,.75,.9,.97,.995])
    knots[3] = 0
    assert np.all(np.diff(knots)>0)
    m['knots'] = np.r_[2*knots[0]-knots[1],knots,2*knots[-1]-knots[-2]]
    return m


def estimate(data,m,day):
    effects = {}
    for k in ('attempt','finish'):
        penalty,b = m[k]
        f = features(data,day,k,penalty)
        effects[k] = f['players']*b[:3]
        effects[k+'Mean'] = f['mu']
        effects[k+'N'] = f['exposure']
    # First-order reduction in made rim shots per 100 opponent field-goal attempts.
    parts = -100*(effects['finishMean']*effects['attempt']+effects['attemptMean']*effects['finish'])
    return dict(**effects,parts=parts,value=parts.sum(axis=1),minutes=f['minutes'],
                blocks=f['blocks'],fouls=f['fouls'],exposure=effects['attemptN'])


def score(data,m,day):
    f = estimate(data,m,day)
    z = f['value']
    grades = np.rint(np.interp(z,m['knots'],
                             [0,1,20,40,55,70,85,95,99,100])).astype(int)
    rows = []
    from scipy.stats import rankdata
    used = (f['minutes']>0)|(f['exposure']>0)
    ranks = np.zeros(len(grades))
    ranks[used] = 100*(rankdata(z[used])-.5)/used.sum()
    for i,key in enumerate(data[0]):
        minutes,n,rim = f['minutes'][i],f['exposure'][i],f['finishN'][i]
        evidence = ('population' if not used[i] else 'box_only' if not n else
                    'limited' if minutes<100 or n<100 or rim<30 else 'observed')
        rows.append(dict(key=key,grade=int(grades[i]),percentile=round(ranks[i]) if used[i] else None,
                         minutes=float(minutes),blocks=int(f['blocks'][i]),fouls=int(f['fouls'][i]),
                         opponentFGA=int(n),rimAttempts=int(rim),evidence=evidence,
                         deterrence=-float(f['attempt'][i].sum()),suppression=-float(f['finish'][i].sum()),
                         value=float(f['value'][i]),highLimited=bool(grades[i]>=90 and evidence!='observed'),validation='descriptive_only'))
    return rows
