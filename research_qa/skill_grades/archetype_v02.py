"""Role research. Usage and assignments only. No grade or outcome quality inputs."""
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from scipy.optimize import nnls, linear_sum_assignment
from archetypes import load,eligible,factors,classify,fit,EMPTY

F='handler ast iso dribble catchDrive offScreen spot stationary3 movement3 cut roll pop post oreb crash screen three'.split()
# Role name, features used for alignment, required direct evidence
RULES=[
 ('Ball-screen organizer','handler ast','handler'),
 ('Isolation creator','iso dribble','iso'),
 ('Catch-and-drive attacker','catchDrive','catchDrive'),
 ('Spot-up spacer','stationary3 spot three','stationary3'),
 ('Movement shooter','offScreen movement3','offScreen movement3'),
 ('Cutter','cut','cut'),
 ('Offensive rebounder','oreb crash','oreb'),
 ('Roll screener','roll screen','roll'),
 ('Pop screener','pop','pop'),
 ('Post option','post','post')]
NAMES=[r[0] for r in RULES]


def per40(x):
    return x.fillna(0).div(x['min'].clip(lower=1),axis=0)*40


def train(x):
    ref=x[eligible(x)&(x['min']>=150)]
    r=per40(ref)
    scale=r[F].quantile(.95)
    z=(r[F]/scale).clip(upper=1.5).to_numpy()
    b=factors(z,len(RULES))
    t=np.array([[float(f in cols.split()) for f in F] for _,cols,_ in RULES])
    t/=np.linalg.norm(t,axis=1,keepdims=True)
    _,idx=linear_sum_assignment(-t@b.T)
    assert ((t*b[idx]).sum(axis=1)>.4).all()
    return scale,b[idx],r


def style(x,model):
    scale,b,_=model
    z=(per40(x)[F]/scale).clip(upper=1.5).to_numpy()
    w=np.array([nnls(b.T,v)[0] for v in z])
    for j,(_,_,e) in enumerate(RULES):
        w[x[e.split()].max(axis=1).fillna(0).to_numpy()<3,j]=0
    w[~eligible(x).to_numpy()]=0
    order=np.argsort(-w,axis=1,kind='stable')
    a,b=order[:,0],order[:,1]
    lead,alt=w[np.arange(len(w)),a],w[np.arange(len(w)),b]
    return pd.DataFrame(dict(primary=np.where(lead>0,np.array(NAMES)[a],EMPTY),
        secondary=np.where((lead>0)&(alt>=.7*lead),np.array(NAMES)[b],'')),index=x.index)


def profile(x,model,position):
    out=style(x,model)
    valid=out.primary!=EMPTY
    r=per40(x)
    ref=model[2]
    def pct(k):
        v=np.sort(ref[k].to_numpy())
        return pd.Series(np.searchsorted(v,r[k],side='left')/len(v),index=x.index)
    # Rank volume in each overlapping report separately, never add event counts.
    creation=(.35*pct('handler')+.25*pct('drive')+.2*pct('iso')+
              .1*pct('handlerPass')+.1*pct('ast'))
    known=valid&x[['handler','drive','iso']].count(axis=1).ge(2)
    team=x.index.str.split(':').str[-1]
    rank=creation.where(known).groupby(team).rank(ascending=False,method='min')
    out['creation']=EMPTY
    out.loc[known,'creation']='Off ball'
    out.loc[known&(creation>=.60),'creation']='Secondary creator'
    out.loc[known&(creation>=.75)&(rank==1),'creation']='Primary creator'
    guard=position.reindex(x.index).isin(['PG','SG','G'])
    out['scoring_guard']=valid&guard&(pct('fga')>=.75)&(pct('dribble')>=.65)&(pct('iso').ge(.60)|pct('dribble3').ge(.75))
    front=(pct('screen')>=.70)|(pct('post')>=.75)
    big=front&((pct('big')>=.6)|position.reindex(x.index).isin(['C','PF']))
    # Pass destinations are partial proxies for ball movement.
    bigpass=(x.postPass.ge(3)&(x.postPass/x.post>=.20))|(x.screenPass.ge(3)&(x.screenPass/x.screen>=.08))
    out['facilitating_big']=valid&big&bigpass&(pct('ast')>=.40)
    pass_event=(x.drivePass.ge(3)&(x.drivePass/x.drive>=.25))|bigpass
    out['connector']=known&(creation<.60)&(pct('ast')>=.50)&(pct('fga')<.65)&pass_event&~out.facilitating_big
    return out


def history(d,x,styles):
    """Historical comparison only. No attribution of past deployment to current team."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    h=pd.read_csv(d/'history.csv',dtype={'athlete_id':str,'team_id':str})
    h=h[h.season==2026]
    counts=['minutes','three_pa','fga','fta','ast','oreb','dreb','tov']
    p=h.groupby('athlete_id')[counts].sum()
    p=p[p.minutes>=200]
    players=x.index.str.split(':').str[0]
    features=p.reindex(players)
    features.index=x.index
    features=40*features.drop(columns='minutes').div(features.minutes,axis=0)
    avail=features.notna().all(axis=1)
    team=np.array([int(k.split(':')[1]) for k in x.index])
    train=avail&(x['min']>=150)&(styles!=EMPTY)
    test=train&(team%5==0)
    target=avail&(x['min']<80)
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500))
    model.fit(features[train&~test],styles[train&~test])
    result=pd.Series('',index=x.index)
    for group,label in [(test,'held'),(target,'limited')]:
        prob=model.predict_proba(features[group])
        pred=pd.Series(model.classes_[prob.argmax(axis=1)],index=x.index[group])
        use=prob.max(axis=1)>=.55
        print('history',label,len(pred),sum(use))
        if label=='held':
            print('correct',sum(pred==styles[group]),sum(pred[use]==styles[pred[use].index]),
                  'majority',sum(styles[group]==styles[train&~test].mode()[0]))
        else:
            result.loc[pred[use].index]=pred[use]
    return result


def check(old,new,a,b):
    added=new['min']-old['min']
    for col in ['primary','creation']:
        ok=(added>0)&(a[col]!=EMPTY)&(b[col]!=EMPTY)
        print(col,ok.sum(),(ok&(a[col]==b[col])).sum())
    for name in ['Cutter','Offensive rebounder']:
        print(name,(b.primary==name).sum(),(b.secondary==name).sum())
    print('both',(b.primary.isin(NAMES[5:7])&b.secondary.isin(NAMES[5:7])).sum())
    def compare(name,mask,fields):
        for f in fields:
            diff=new[f]-old[f]
            ok=mask&(added>0)&(diff>=0)
            print(name,f,ok.sum(),round(40*diff[ok].sum()/added[ok].sum(),2) if ok.any() else None)
    for s in NAMES[5:7]:
        compare(s,a.primary==s,['cut','oreb'])
    for label in ['Primary creator','Secondary creator','Off ball']:
        compare(label,a.creation==label,['handler','drive','ast'])
    for col in ['scoring_guard','facilitating_big','connector']:
        compare(col,a[col],['fga','ast'])
    print('guard creation',b[b.scoring_guard].creation.value_counts().to_dict())


def run(d):
    old,new=[load(d/f'roles{i}.json') for i in [10,12]]
    roster=json.loads((d/'baydata/data/roster_2027_advanced.json').read_text())
    meta=pd.DataFrame({str(i)+':'+str(t):[n,roster['teams'][str(t)],p,str(t)]
        for i,n,t,p,*_ in roster['players']},index=['player','team','position','id']).T
    assert old.index.equals(new.index) and set(old.index)==set(meta.index)
    model=train(old)
    a,b=[profile(x,model,meta.position) for x in (old,new)]
    assert profile(new.iloc[::-1],model,meta.position).sort_index().equals(b)
    assert not b.primary.str.contains('Handoff').any() and not b.secondary.str.contains('Handoff').any()
    assert not (b.primary==b.secondary).any()
    assert (b.loc[new['min']<80,'primary']==EMPTY).all()
    assert not b[b.creation=='Primary creator'].index.str.split(':').str[-1].duplicated().any()
    print(b.primary.value_counts().to_dict(),b.creation.value_counts().to_dict(),b.iloc[:,3:].sum().to_dict())
    check(old,new,a,b)
    b['prior_style_candidate']=history(d,new,b.primary)
    prior=classify(new,fit(old))[0]
    b=b.join(prior[['defense','alternate']])
    print('handoff reassignment',b[prior.offense=='Handoff receiver'].primary.value_counts().to_dict())
    return b,meta.loc[b.index],new


if __name__=='__main__':
    d=Path(sys.argv[1])
    result,meta,new=run(d)
    result.to_json(d/'roles02.private.json',orient='index')
