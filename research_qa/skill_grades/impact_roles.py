"""Offline extensions of the combined forecast. Never regenerate the frozen file."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from impact_player import panel, verified, design
from impact_defense import signals, regular
from impact_offense import offense
from impact_v4 import rates, load

STATS = ['stl','blk','pf','dreb']
GRADES = ['perimeter','interior','rim','dreb','battle']


def roles(u, position, minutes):
    # Mix assignments with 30 pseudo-matchups by listed position.
    counts = u[['guard','wing','big']].mul(minutes+100,axis=0)
    prior = pd.DataFrame([{'G':[.7,.25,.05],'F':[.15,.5,.35],'C':[.05,.15,.8]}
                          .get(p,[1/3]*3) for p in position],index=u.index,columns=counts.columns)
    mix = (counts+30*prior).div(counts.sum(axis=1)+30,axis=0)
    g,w,b = mix.to_numpy().T
    size = position.map({'G':0.,'F':.5,'C':1.}).fillna(.4)
    switch = size*4*b*(1-b)
    return pd.DataFrame(dict(point=g,wing=w,forward=size*w,interior=b,
                             switch=switch),index=u.index).pipe(lambda x:x.div(x.sum(axis=1),axis=0))


def history(box, prior, ids):
    def totals(x):
        a = x.groupby('id')[STATS+['minutes']].sum()
        a['load'] = a.minutes/x.groupby('id').size()
        return a.reindex(ids).fillna(0)
    now,old = totals(box),totals(prior)
    drift = (now.load-old.load).abs()*now.minutes/(now.minutes+100)
    mass = (.35*old.minutes).clip(upper=180)/(1+drift/10)
    out = {}
    for k,pseudo in zip(STATS,[200,160,100,90]):
        avg = now[k].sum()/now.minutes.sum()
        prev = old[k]/old.minutes.clip(lower=1)
        out[k] = 40*(now[k]+avg*pseudo+mass*prev)/(now.minutes+pseudo+mass)
    return pd.DataFrame(out)


def context(train,ids,base):
    # Raw lineups retain between-team strength. Compare other defenders excluding self.
    from scipy.sparse import csr_matrix
    def matrix(lineups):
        col = ids.get_indexer(np.array(list(lineups)).ravel())
        keep = col>=0
        return csr_matrix((np.ones(keep.sum()),(np.arange(len(train)).repeat(5)[keep],col[keep])),
                          shape=(len(train),len(ids)))
    o,d = matrix(train.o),matrix(train.d)
    w = train.poss.to_numpy()
    exposure = d.T@w
    threat = o@base[0]
    groups = pd.Series(threat*w,index=train.index).groupby([train.gameId,train.teamId])
    team = groups.transform('sum')/train.groupby(['gameId','teamId']).poss.transform('sum')
    return pd.DataFrame(dict(schedule=(d.T@(w*team.values))/(exposure+120),
        lineup=(d.T@(w*(threat-team.values)))/(exposure+120),
        help=(d.T@(w*(d@base[1]))-exposure*base[1])/(exposure+120)),index=ids)


def grades(folder,ids):
    g,p = [json.loads((folder/k).read_text()) for k in ['grades.json','possession.json']]
    assert g['through']==p['through']=='2026-12-16'
    assert set(g['grades'])==set(p['possessionBattle'])
    x = pd.DataFrame.from_dict(g['grades'],orient='index')
    x['battle'] = pd.Series(p['possessionBattle'])
    x.index = x.index.str.split(':').str[0]
    assert x.index.is_unique
    return x[GRADES].reindex(ids)


def extension(root,folder,prior,hist,late):
    def add(day,box,train,ids,f,scores):
        offense(root,hist)(day,box,train,ids,f,scores)
        base = scores['combined']
        a,b,y,w = design(train,ids)
        residual = y-a@base[0]+b@base[1]
        minutes = box.groupby('id').minutes.sum().reindex(ids)
        info = json.loads((root/f'f{day:02}.json').read_text())['players']
        pos = pd.Series({i:info.get(i,{}).get('latest',{}).get('position') for i in ids})
        s = signals(root,day,ids,minutes)
        mix = roles(s['usage'],pos,minutes)
        h = history(box,prior,ids)
        ctx = context(train,ids,base)
        actions = s['actions']
        blocks = {}
        for role,keys in dict(point=['drive','screen'],wing=['iso','drive'],
                              forward=['post','iso'],interior=['post','drive'],
                              switch=['screen','iso','drive']).items():
            x = actions.filter(regex='^('+'|'.join(keys)+')_')
            blocks[role] = x.mul(mix[role],axis=0)
        role = pd.concat(blocks,axis=1)
        joint = pd.concat([role,h,ctx],axis=1)
        variants = dict(roles=role,history=h,context=ctx,joint=joint,
                        boxonly=rates(box)[STATS].reindex(ids))
        variants.update({k:ctx[[k]] for k in ctx})
        if late:
            assert day==13
            g = grades(folder,ids)
            print('grade coverage',g.dropna().shape)
            variants.update({k:g[[k]] for k in GRADES})
            variants.update(grades=g,allin=pd.concat([joint,g],axis=1))
        for name,x in variants.items():
            z = regular(x)
            model = Ridge(alpha=20000*z.shape[1],fit_intercept=False)
            model.fit(-(b@z),residual,sample_weight=w)
            change = .25*(z@model.coef_)
            scores[name] = base+np.stack([np.zeros_like(change),change])
    return add


def run(root,archive,folder):
    past = load(archive)
    prior = past[past.season==2026]
    assert prior.date.max()<'2026-10-01'
    hist = rates(prior)
    hist['minutes'] = np.log1p(prior.groupby('id').minutes.sum())
    data = verified(root)
    for late in [False,True]:
        subset = data if not late else data[(data.date<='2026-12-13')|(data.date>='2026-12-19')]
        out = [panel(root,d,subset,extension(root,folder,prior,hist,late))
               for d in ([13] if late else [7,13])]
        frames = [r[0] for r in out]
        t = pd.concat(frames)
        assert t.index.is_unique
        ix = np.random.default_rng(42).integers(len(t),size=(3000,len(t)))
        keys = ['combined','roles','history','boxonly','context','joint']
        keys += ["schedule","lineup","help"]
        if late:
            keys += GRADES+['grades','allin']
        for k in keys:
            diff = t[k+'_net']-t.combined_net
            boot = 100*diff.values[ix].sum(1)/t.null.values[ix].sum(1)
            print(k,np.round([*[100*x[k+'_net'].sum()/x.null.sum() for x in frames+[t]],
                  100*t[k+'_d'].sum()/t.null.sum(),*np.quantile(boot,[.025,.975])],5))
        p = out[-1][1]
        p = p[(p.oexp>=10)&(p.dexp>=10)&p.total.notna()]
        for pos,g in p.groupby('position'):
            if len(g)>=50:
                print(pos,len(g),*[round(g[k+'d'].corr(g.dobs),4) for k in keys])


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
