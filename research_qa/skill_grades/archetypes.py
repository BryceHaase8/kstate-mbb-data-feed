"""Exploratory DI deployment roles. No skill grades or staff data required."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.decomposition import NMF
from scipy.optimize import nnls, linear_sum_assignment

FEATURES='handler ast iso dribble catchDrive offScreen handoff spot stationary3 movement3 cut roll pop post oreb screen three'.split()
ROLES={
 'Ball-screen organizer':['handler','ast'],
 'Isolation creator':['iso','dribble'],
 'Catch-and-drive attacker':['catchDrive'],
 'Spot-up spacer':['stationary3','spot','three'],
 'Movement shooter':['offScreen','movement3'],
 'Handoff receiver':['handoff'],
 'Cutter / glass attacker':['cut','oreb'],
 'Roll screener':['roll','screen'],
 'Pop screener':['pop'],
 'Post option':['post']}
MATCH=['guard','wing','big']
DEF=['Guard matchup','Wing matchup','Big matchup']
EMPTY='Unclassified'


def load(path):
    x=pd.read_json(path,orient='index').sort_index()
    assert len(x)==5587 and x.index.is_unique
    assert (x.fillna(0)>=0).all().all() and np.isfinite(x.fillna(0)).all().all()
    return x


def eligible(x):
    # Only interpret sparse play-type rows as low recorded frequency for linked profiles.
    return (x['min']>=80)&(x[['stationary','movement','dribble']].count(axis=1)>=2)&(
        x[['handler','screen','spot','cut','post','iso','handoff','offScreen']].count(axis=1)>=3)


def rates(x):
    return x[FEATURES].fillna(0).div(x['min'].clip(lower=1),axis=0)*40


def factors(z,k):
    m=NMF(k,init='nndsvda',random_state=7,max_iter=2000,tol=1e-5).fit(z)
    return m.components_/np.linalg.norm(m.components_,axis=1,keepdims=True)


def label(b):
    targets=np.array([[float(f in features) for f in FEATURES] for features in ROLES.values()])
    targets/=np.linalg.norm(targets,axis=1,keepdims=True)
    row,col=linear_sum_assignment(-targets@b.T)
    assert (row==np.arange(len(ROLES))).all()
    assert ((targets*b[col]).sum(axis=1)>.4).all(), 'Review changed factors'
    return b[col]


def fit(x):
    ref=x[(x['min']>=150)&eligible(x)]
    r=rates(ref)
    scale=r.quantile(.95)
    assert (scale>0).all()
    z=(r/scale).clip(upper=1.5).to_numpy()
    b=label(factors(z,10))
    return scale,b


def project(z,b):
    return np.array([nnls(b.T,v)[0] for v in z])


def classify(x,model):
    scale,b=model
    z=(rates(x)/scale).clip(upper=1.5).to_numpy()
    weights=project(z,b)
    # Require direct evidence for each label. An assisted make alone is insufficient.
    evidence=[['handler'],['iso'],['catchDrive'],['stationary3'],['offScreen','movement3'],
              ['handoff'],['cut','oreb'],['roll'],['pop'],['post']]
    for j,cols in enumerate(evidence):
        weights[x[cols].max(axis=1).fillna(0).to_numpy()<3,j]=0
    weights[~eligible(x).to_numpy()]=0
    def tags(w,names):
        order=np.argsort(-w,axis=1,kind='stable')
        first,second=order[:,0],order[:,1]
        lead=w[np.arange(len(w)),first]
        other=w[np.arange(len(w)),second]
        return np.where(lead>0,np.array(names)[first],EMPTY),np.where((lead>0)&(other>=.70*lead),np.array(names)[second],'')
    primary,secondary=tags(weights,list(ROLES))
    d=x[MATCH].fillna(0).to_numpy(float)
    d[(x[MATCH].count(axis=1)<2)|(d.sum(axis=1)<25)|(x['min']<80)]=0
    defense,alt=tags(d,DEF)
    out=pd.DataFrame(dict(offense=primary,secondary=secondary,defense=defense,alternate=alt),index=x.index)
    assert not (out.offense==out.secondary).any() and not (out.defense==out.alternate).any()
    return out,weights


def responsibility(x,ref):
    # Role volume can coexist with any scoring style. Count each report separately.
    def rate(frame,col):
        return 40*frame[col]/frame['min'].clip(lower=1)
    train=ref[(ref['min']>=150)&eligible(ref)]
    h=rate(x,'handler')
    high,shared=rate(train,'handler').fillna(0).quantile([.85,.60])
    team=x.index.str.split(':').str[-1]
    volume=x.handler.where(eligible(x))
    leader=volume.groupby(team).rank(ascending=False,method='min')==1
    level=pd.Series(EMPTY,index=x.index)
    valid=eligible(x)&x.handler.notna()
    level[valid]='Limited handler'
    level[valid&(h>=shared)]='Supporting handler'
    level[valid&(h>=high)&leader]='Lead handler'
    return level


def follow(old,new,a):
    # Report increments only for observed, nondecreasing endpoints.
    # Opponents and within-team effects are not adjusted here.
    minutes=new['min']-old['min']
    for role,col in zip(ROLES,['handler','iso','catchDrive','stationary3','offScreen','handoff','cut','roll','pop','post']):
        delta=new[col]-old[col]
        mask=(minutes>0)&(delta>=0)&(a.offense!=EMPTY)
        chosen=a.offense==role
        def per40(b):
            return 40*delta[b].sum()/minutes[b].sum()
        print('later',role,int((mask&chosen).sum()),round(per40(mask&chosen),2),round(per40(mask&~chosen),2))
    for role,col in zip(DEF,MATCH):
        change=new[MATCH]-old[MATCH]
        mask=(minutes>0)&(change>=0).all(axis=1)&(change.sum(axis=1)>0)&(a.defense!=EMPTY)
        chosen=a.defense==role
        def share(b):
            return change.loc[b,col].sum()/change.loc[b].to_numpy().sum()
        print('later',role,int((mask&chosen).sum()),round(share(mask&chosen),3),round(share(mask&~chosen),3))


def review(old,new):
    assert old.index.equals(new.index)
    model=fit(old)
    a,_=classify(old,model)
    b,_=classify(new,model)
    follow(old,new,a)
    assert b.equals(classify(new.sample(frac=1,random_state=1),model)[0].sort_index())
    assert (b.loc[new['min']==0,['offense','defense']]==EMPTY).all().all()
    for j,name in enumerate(ROLES):
        features=[FEATURES[i] for i in model[1][j].argsort()[::-1][:3]]
        print(name,int((b.offense==name).sum()),int((b.secondary==name).sum()),*features)
    print(b.defense.value_counts().to_dict())
    for k,s in [('offense','secondary'),('defense','alternate')]:
        for lo,hi in [(80,150),(150,1000)]:
            added=(new['min']>old['min'])&old['min'].between(lo,hi,inclusive='left')
            mask=(a[k]!=EMPTY)&(b[k]!=EMPTY)&added
            print(k,lo,'eligible',int(mask.sum()),'same',int((mask&(a[k]==b[k])).sum()),
                  'retained',int((mask&((a[k]==b[k])|(a[k]==b[s]))).sum()))
        print('assigned, dual, established missing',int((b[k]!=EMPTY).sum()),int((b[s]!='').sum()),
              int(((b[k]==EMPTY)&(new['min']>=150)).sum()))
    print('established',int((new['min']>=150).sum()))
    # Hold out entire teams. Reconstruction measures information retained, not coaching accuracy.
    ref=old[(old['min']>=150)&eligible(old)]
    hold=np.array([int(k.split(':')[1])%5==0 for k in ref.index])
    r=rates(ref)
    z=(r/r[~hold].quantile(.95)).clip(upper=1.5).to_numpy()
    for k in range(7,12):
        basis=factors(z[~hold],k)
        pred=project(z[hold],basis)@basis
        print(k,len(pred),round(float(np.sqrt(np.mean((z[hold]-pred)**2))),4))
    b["initiation"]=responsibility(new,old)
    print(b.initiation.value_counts().to_dict())
    return b


if __name__=='__main__':
    d=Path(sys.argv[1])
    result=review(load(d/'roles10.json'),load(d/'roles12.json'))
    if len(sys.argv)>2:
        result.to_json(sys.argv[2],orient='index')
