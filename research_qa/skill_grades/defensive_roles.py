"""DI defensive deployment. Learn from recorded workload only."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from scipy.optimize import linear_sum_assignment

MATCH=['guard','wing','big']
FEATURES=MATCH+['drivesFaced','screensFaced','postFaced','isoFaced']
NAMES=['Guard / screen defender','Wing defender','Interior / post defender','Drive / isolation defender']
EMPTY='Unclassified'


def exposure(x):
    return x[MATCH].sum(axis=1)


def eligible(x):
    return (x['min']>=80)&(exposure(x)>=25)&x[FEATURES].notna().all(axis=1)


def vector(x,prior,strength):
    # The four action reports can overlap. Never sum them as possessions.
    return (x[FEATURES]+strength*prior).div(exposure(x)+strength,axis=0)


def fit(x,k=4,strength=25):
    ref=x[eligible(x)&(x['min']>=150)].sort_index()
    prior=ref[FEATURES].sum()/exposure(ref).sum()
    v=vector(ref,prior,strength)
    mu,sd=v.mean(),v.std()
    z=((v-mu)/sd).clip(-3,3)
    centers=KMeans(k,n_init=30,random_state=14).fit(z).cluster_centers_
    if k==4:
        signature=np.array([centers[:,[0,4]].mean(axis=1),centers[:,1],
                            centers[:,[2,5]].mean(axis=1),centers[:,[3,6]].mean(axis=1)])
        _,order=linear_sum_assignment(-signature)
        if (signature[np.arange(k),order]<=0).any():raise ValueError('Review cluster alignment')
        centers=centers[order]
    return prior,strength,mu,sd,centers


def assign(x,model):
    prior,strength,mu,sd,centers=model
    a=x.loc[eligible(x)]
    z=((vector(a,prior,strength)-mu)/sd).clip(-3,3).to_numpy()
    dist=((z[:,None,:]-centers[None,:,:])**2).sum(axis=2)
    return pd.Series(dist.argmin(axis=1),index=a.index)


def score(x,model):
    assert len(model[-1])==4
    out=pd.DataFrame({'role':EMPTY,'matchup':EMPTY,'alternate':''},index=x.index)
    label=assign(x,model)
    out.loc[label.index,'role']=label.map(dict(enumerate(NAMES)))
    good=(x['min']>=80)&(exposure(x)>=25)&x[MATCH].notna().all(axis=1)
    counts=x.loc[good,MATCH].to_numpy()
    order=np.argsort(-counts,axis=1,kind='stable')
    first,second=order[:,0],order[:,1]
    m=np.arange(len(counts))
    out.loc[good,'matchup']=np.array(MATCH)[first]
    out.loc[good,'alternate']=np.where(counts[m,second]>=.70*counts[m,first],np.array(MATCH)[second],'')
    return out


def compare(old,new):
    # Test on later chances of players from teams excluded from all fitting.
    hold=pd.Series([int(i.split(':')[1])%5==0 for i in old.index],index=old.index)
    delta=new[FEATURES]-old[FEATURES]
    ok=hold&eligible(old)&(new['min']>old['min'])&(delta>=0).all(axis=1)&(exposure(delta)>0)
    train=old[~hold&eligible(old)&(old['min']>=150)]
    test=old[ok]
    actual=delta[ok]
    n=exposure(actual)
    print('test players/chances',len(test),int(n.sum()))
    def evaluate(label):
        means=train[FEATURES].groupby(label).sum().div(exposure(train).groupby(label).sum(),axis=0)
        y=actual.div(n,axis=0).to_numpy()
        pred=means.loc[label.loc[test.index]].to_numpy()
        loss=np.average((y-pred)**2,axis=0,weights=n)
        return np.round([loss[:3].mean(),loss[3:].mean()],6)
    base=old.loc[eligible(old),MATCH].idxmax(axis=1)
    print('matchup only',evaluate(base))
    for k in [3,4,5,6]:
        for strength in ([0,25,50] if k==4 else [25]):
            model=fit(train,k,strength)
            print(k,strength,evaluate(assign(old,model)))


def check(old,new,model):
    a,b=score(old,model),score(new,model)
    added=new['min']>old['min']
    r=eligible(old)&eligible(new)&added
    print('retained',int((r&(a.role==b.role)).sum()),int(r.sum()))
    delta=new[FEATURES]-old[FEATURES]
    observed=added&eligible(old)&(delta>=0).all(axis=1)&(exposure(delta)>0)
    for role in NAMES:
        sub=delta[observed&(a.role==role)]
        print(role,len(sub),int(exposure(sub).sum()),(100*sub.sum()/exposure(sub).sum()).round(1).tolist())
    print('roles',b.role.value_counts().to_dict())
    print('matchups',b.matchup.value_counts().to_dict())
    for lo,hi in [(0,80),(80,150),(150,1000)]:
        mask=new['min'].between(lo,hi,inclusive='left')
        print(lo,int((eligible(new)&mask).sum()),int(mask.sum()))


def tag_fit(x):
    ref=x[eligible(x)&(x['min']>=150)]
    mu=ref[FEATURES].sum()/exposure(ref).sum()
    return mu,vector(ref,mu,25).quantile(.75)


def tags(x,params):
    mu,q=params
    v=vector(x,mu,25)
    return (v[FEATURES[3:]]>=q[FEATURES[3:]]).where(eligible(x))


def tag_check(old,new):
    hold=pd.Series([int(i.split(':')[1])%5==0 for i in old.index],index=old.index)
    train=old[~hold&eligible(old)&(old['min']>=150)]
    params=tag_fit(train)
    label=tags(old,params)
    matchup=old.loc[eligible(old),MATCH].idxmax(axis=1)
    delta=new[FEATURES]-old[FEATURES]
    ok=eligible(old)&(new['min']>old['min'])&(delta>=0).all(axis=1)&(exposure(delta)>0)
    n=exposure(delta)
    for c in FEATURES[3:]:
        index=old.index[hold&ok]
        target=(delta[c]/n).loc[index]
        def error(by):
            group=train[c].groupby(by).sum()/exposure(train).groupby(by).sum()
            return (target-by.loc[index].map(group))**2
        base=error(matchup)
        enriched=error(matchup+'-'+label[c].astype(str))
        assert enriched.notna().all()
        # Paired team bootstrap. One resample unit per held team.
        diff=pd.DataFrame({'w':n.loc[index],'d':(base-enriched)*n.loc[index]})
        blocks=diff.groupby(index.str.split(':').str[-1]).sum().to_numpy()
        rng=np.random.default_rng(14)
        boot=blocks[rng.integers(len(blocks),size=(2000,len(blocks)))].sum(axis=1)
        print(c,'gain %',round(100*diff.d.sum()/(base*diff.w).sum(),2),
              'interval',np.round(np.quantile(boot[:,1]/boot[:,0],[.025,.975]),6))
        for name in MATCH:
            g=ok&matchup.eq(name).reindex(old.index,fill_value=False)
            print(name,*[round(100*delta.loc[t,c].sum()/n[t].sum(),2)
                         for t in [g&label[c].eq(True),g&label[c].eq(False)]])
