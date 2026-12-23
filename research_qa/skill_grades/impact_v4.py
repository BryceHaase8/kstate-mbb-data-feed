"""Offline player-to-team validation. No publisher or player output."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

def load(folder):
    files=sorted(folder.glob('games_*.json'))
    assert len(files)==128
    data=[]
    for file in files:
        doc=json.loads(file.read_text())
        for i,rows in doc['players'].items():
            data.extend([i,*r] for r in rows if r[0]>=2021 and r[9]>0)
    x=pd.DataFrame(data,columns=['id']+doc['fields'])
    assert not x.duplicated(['id','gameId']).any()
    return x

stats='pts reb ast stl blk tov pf fgm fga threePm threePa ftm fta oreb dreb'.split()
def games(x):
    a=x.groupby(['gameId','team']).agg(dict.fromkeys(stats+['minutes'],'sum')|
        dict.fromkeys(['teamScore','opponentScore','opponent','date','homeAway'],'first')).reset_index()
    a['est']=a.fga+.44*a.fta-a.oreb+a.tov
    a=a[(a.minutes.between(190,300))&(a.est>35)&(a.pts==a.teamScore)]
    b=a.merge(a[['gameId','team','opponent','est','teamScore']],left_on=['gameId','opponent','team'],
              right_on=['gameId','team','opponent'],suffixes=('','_opp'))
    b=b[b.teamScore_opp==b.opponentScore].copy()
    b['eff']=200*b.teamScore/(b.est+b.est_opp)
    b['home']=b.homeAway.map({'home':1,'away':-1}).fillna(0)
    return b

def context(g):
    t=g.team.unique()
    o=d=pd.Series(0.,index=t)
    for _ in range(12):
        def adj(z,team):
            return z.groupby(team).sum()/(team.value_counts()+5)
        e=g.eff-g.eff.mean()-1.5*g.home
        o,d=adj(e+g.opponent.map(d),g.team),adj(g.team.map(o)-e,g.opponent)
    return pd.DataFrame({'off':o,'defense':d})

def rates(x):
    a=x.groupby('id')[stats+['minutes']].sum()
    per=a[stats].sum()/a.minutes.sum()
    r=40*(a[stats]+120*per)/(a.minutes.values[:,None]+120)
    r['efficiency']=r.pts-1.1*(r.fga+.44*r.fta)
    return r[['efficiency','pts','ast','tov','stl','blk','pf','oreb','dreb','threePa','fta']]

def sample(x,y,start,end,snapshot=None):
    stamp=f'{y-1}-12-'
    lo,hi=stamp+str(start).zfill(2),stamp+str(end)
    pre=x[(x.season==y)&(x.date<=lo)]
    if snapshot is not None:
        assert snapshot.date.max()<=lo and snapshot.season.eq(y).all()
        pre=snapshot
    prior=x[x.season==y-1]
    assert prior.date.max()<pre.date.min()
    g=games(pre)
    post=games(x[(x.season==y)&(x.date>lo)&(x.date<=hi)])
    assert post.date.min()>pre.date.max()
    p=pre.groupby(['id','team']).minutes.sum().reset_index().set_index('id')
    p=p.join(rates(pre)).join(rates(prior).add_prefix('old_'))
    p['load']=p.minutes/pre.groupby('team').gameId.nunique().reindex(p.team).values
    p['share']=p.minutes/p.groupby('team').minutes.transform('sum')
    cols=[c for c in p if c not in ['team','minutes','share','schedule']]
    # Missing historical rates use that season's population mean.
    p[cols]=p[cols].fillna(p[cols].mean())
    team=p[cols].mul(p.share,axis=0).groupby(p.team).sum().join(context(g))
    z=post[['gameId','team','opponent','home','eff']].join(team,on='team').join(team.add_prefix('opp_'),on='opponent').dropna()
    z['season']=y
    z['cut']=start
    return z,p,cols

def fit(train,test,cols):
    sc=StandardScaler()
    m=Ridge(alpha=500).fit(sc.fit_transform(train[cols]),train.eff)
    return m.predict(sc.transform(test[cols]))

def evaluate(z,cols):
    models={'context':['home','off','opp_defense'],
            'box':['home']+cols+['opp_'+c for c in cols]}
    models['both']=models['context']+models['box'][1:]
    models['offense']=models['context']+cols
    models['defense']=models['context']+['opp_'+c for c in cols]
    for y in [2025,2026,2027]:
        train=z[z.season<y]
        b=z[z.season==y].copy()
        assert not set(train.gameId)&set(b.gameId)
        for key,features in models.items():
            b[key]=fit(train,b,features)
        b=b[b.groupby('gameId').gameId.transform('size')==2]
        print(y,len(b)//2)
        for k in models:
            err=b[k]-b.eff
            margin=2*(err-err.groupby(b.gameId).transform('mean'))
            print(k,round(np.mean(abs(err)),3),round(np.mean(abs(margin)),3))
        yield b


def margin(x):
    return 2*(x-x.groupby(level=0).transform('mean'))

def comparison(b,folder):
    from sklearn.linear_model import LinearRegression
    # Calibrate both teams' minute-weighted V3 gap and model margins
    # on Dec 8-13 only. Score Dec 14-22 without refitting.
    blocks=[]
    for day,g in b.groupby('cut'):
        scores=pd.read_json(folder/f'v3{day:02}.json',dtype={'id':str})
        ratings=(scores.val*scores['min']).groupby(scores.team).sum()/scores.groupby('team')['min'].sum()
        g=g.copy()
        g['v3']=g.team.map(ratings)
        g=g.dropna(subset=['v3'])
        g=g[g.groupby('gameId').gameId.transform('size')==2].set_index('gameId')
        assert g.index.nunique()>50
        for k in ['eff','context','both','v3','home']:
            g[k]=margin(g[k])
        blocks.append(g[~g.index.duplicated()])
    a,t=blocks
    print('matched',len(a),len(t))
    for keys in [['home','v3'],['home','context'],['home','context','v3'],['home','both'],['home','both','v3']]:
        m=LinearRegression(fit_intercept=False).fit(a[keys],a.eff)
        err=abs(m.predict(t[keys])-t.eff)
        print(keys,round(err.mean(),3))

def paired(results):
    rng=np.random.default_rng(42)
    for key in ['offense','defense','both']:
        gains=[]
        for b in results:
            g=b.set_index('gameId')
            diff=abs(margin(g.context-g.eff))-abs(margin(g[key]-g.eff))
            gains.extend(diff[~diff.index.duplicated()])
        boot=rng.choice(gains,(2000,len(gains))).mean(axis=1)
        print(key,len(gains),round(np.mean(gains),3),np.quantile(boot,[.025,.975]).round(3))

if __name__=='__main__':
    past,current=map(Path,sys.argv[1:3])
    x=pd.concat([load(past),load(current)],ignore_index=True)
    panels=[]
    for y in range(2022,2028):
        for start,end in [(7,13),(13,22)]:
            snap=load(Path(sys.argv[3])/f"{start:02}"/"public/portal_game_logs_2027") if y==2027 and len(sys.argv)>3 else None
            z,p,cols=sample(x,y,start,end,snap)
            panels.append(z)
    results=list(evaluate(pd.concat(panels,ignore_index=True),cols))
    paired(results)
    if len(sys.argv)>3:comparison(results[-1],Path(sys.argv[3]))
