"""Research only. Offense and defense relative to a team's rotation."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.linear_model import Ridge
from impact_v4 import rates,load

def verified(root):
    df=pd.read_json(root/'lineups.jsonl',lines=True,dtype={'gameId':str,'teamId':str})
    outcomes=load(root/'public/portal_game_logs_2027')
    dates=outcomes.groupby('gameId').date.first()
    df['date']=df.gameId.map(dates)
    # No points with zero estimated opportunities. Drop whole games for invalid groups.
    bad=(df.poss<0)|((df.poss==0)&(df.pts!=0))
    df=df[~df.gameId.isin(df.gameId[bad]) & (df.poss>0) & df.date.notna()].copy()
    counts=df.groupby(['gameId','teamId']).poss.sum()
    good=counts.groupby(level=0).agg(['min','max','size'])
    ok=(good['min']>=40)&(good['max']-good['min']<=8)&(good['size']==2)
    return df[df.gameId.isin(good.index[ok])].reset_index(drop=True)

def design(g,ids):
    n=len(g)
    w=g.poss.to_numpy()
    keys=pd.factorize(g.gameId+'_'+g.teamId)[0]
    G=sparse.csr_matrix((np.ones(n),(np.arange(n),keys)))
    mean=sparse.diags(1/(G.T@w))@G.T@sparse.diags(w)
    def center(lineups):
        idx=ids.get_indexer(np.asarray(list(lineups)).ravel())
        mask=idx>=0
        m=sparse.csr_matrix((np.ones(mask.sum()),(np.repeat(np.arange(n),5)[mask],idx[mask])),shape=(n,len(ids)))
        return m-G@(mean@m)
    y=100*g.pts.to_numpy()/w
    return center(g.o),center(g.d),y-G@(mean@y),w

def split_total(total,off,defense):
    tilt=(off-defense)/2
    return np.stack([total/2+tilt,total/2-tilt])

def fit(a,b,y,w,f,early):
    # Global coefficients on player features plus shrunken individual residuals.
    L=sparse.hstack([a,-b],format='csr')
    X=np.column_stack([a@f,-(b@f)])
    ridge=Ridge(alpha=5000,fit_intercept=False).fit(X,y,sample_weight=w)
    base=np.stack(np.split(ridge.coef_,2))@f.T
    def residual(target):
        m=Ridge(alpha=2000,fit_intercept=False,solver='lsqr',tol=1e-7)
        return m.fit(L,target,sample_weight=w).coef_.reshape(2,-1)
    ix=[0,f.shape[1]]
    minutes=Ridge(alpha=5000,fit_intercept=False).fit(X[:,ix],y,sample_weight=w)
    # Learn the translation from Nov 22 features to later games, all inside training.
    A,B,Y,W,F=early
    Z=np.column_stack([A@F,-(B@F)])
    future=Ridge(alpha=20000,fit_intercept=False).fit(Z,Y,sample_weight=W)
    prior=future.coef_.reshape(2,-1)@f.T
    return {'minutes':np.outer(minutes.coef_,f[:,0]),
            'forward':prior,'updated':prior+residual(y-L@prior.ravel()),'quarter':base*.25,
            'box':base,'lineup':residual(y),'blend':base+residual(y-X@ridge.coef_)}

def panel(root,day,all_rows,extension=None):
    stamp=f'2026-12-{day:02}'
    cut=stamp
    end='2026-12-13' if day==7 else '2026-12-22'
    folder=root if day==22 else root/f'{day:02}'
    box=load(folder/'public/portal_game_logs_2027')
    assert box.date.max()<=cut
    def tree(k):return set((root/f'tree{k:02}').read_text().splitlines())
    valid={r.split()[-1].split('.')[0] for r in tree(day)&tree(22)}
    train=all_rows[all_rows.gameId.isin(valid)&(all_rows.date<=cut)&all_rows.gameId.isin(box.gameId)]
    test=all_rows[(all_rows.date>cut)&(all_rows.date<=end)]
    if day!=22:assert train.date.max()<test.date.min()
    info=json.loads((root/('current.json' if day==22 else f'f{day:02}.json')).read_text())['players']
    m=box.groupby('id').minutes.sum()
    f=rates(box)
    # Workload as a separate benchmark and a feature, averaged per team game.
    team=box.groupby('id').team.last()
    f.insert(0,'load',m/team.map(box.groupby('team').gameId.nunique()))
    f=((f-f.mean())/f.std()).clip(-4,4)
    ids=f.index
    pos=pd.Series({i:info.get(i,{}).get('latest',{}).get('position') for i in ids})
    a,b,y,w=design(train,ids)
    nov=box[box.date<='2026-11-22']
    ef=rates(nov)
    ef.insert(0,'load',nov.groupby('id').minutes.sum()/nov.groupby('id').team.last().map(nov.groupby('team').gameId.nunique()))
    ef=((ef-ef.mean())/ef.std()).clip(-4,4).reindex(ids).fillna(0)
    later=train[train.date>'2026-11-22']
    assert later.date.min()>nov.date.max()
    scores=fit(a,b,y,w,f.to_numpy(),(*design(later,ids),ef.to_numpy()))
    site=pd.read_json(root/f'v3{day:02}.json',dtype={'id':str}).set_index('id').val
    total=site.reindex(ids).fillna(0).to_numpy()
    scores['site']=np.array([total*.5,total*.5])
    # Preserve existing total, let box evidence allocate offense versus defense.
    scores['split']=split_total(total,*scores['quarter'])
    assert np.allclose(scores['split'].sum(axis=0),total)
    if day==22:
        if extension is not None:
            extension(day,box,train,ids,f,scores)
        out=pd.DataFrame(dict(minutes=m,position=pos,team=team,total=site.reindex(ids)))
        out['offense'],out['defense']=scores['split']
        out.loc[out.total.isna(),['offense','defense']]=np.nan
        return out
    scores['hybrid']=(scores['site']+scores['quarter'])/2
    if extension is not None:
        extension(day,box,train,ids,f,scores)
        if day==7:test=test[test.date>"2026-12-08"]
    print('cut',day,'players',len(ids),'games',train.gameId.nunique(),test.gameId.nunique(),'poss',round(test.poss.sum()))
    a,b,y,w=design(test,ids)
    # Stress test identical player forecasts against efficiency per scoring
    # opportunity, counting second chances separately on the same sample.
    ca,cb,cy,cw=design(test.assign(poss=test.chances),ids)
    rows={'game':test.gameId.values,'weight':w,'null':w*y*y}
    rows['chance_null']=cw*cy*cy
    for name,(off,deff) in scores.items():
        cp=ca@off-cb@deff
        rows[name+'_chance']=cw*(2*cy*cp-cp**2)
        for side,pred in [('o',a@off),('d',-b@deff),('net',a@off-b@deff)]:
            rows[name+'_'+side]=w*(2*y*pred-pred**2)
    # Player-level association with held-out within-game lineup performance.
    players=pd.DataFrame(dict(minutes=m,position=pos,team=team,total=site.reindex(ids)))
    players['offense'],players['defense']=scores['split']
    players.loc[players.total.isna(),['offense','defense']]=np.nan
    for side,Z,sign in [('o',a,1),('d',b,-1)]:
        exposure=Z.power(2).T@w
        players[side+'exp']=exposure
        players[side+'obs']=sign*(Z.T@(w*y))/np.maximum(exposure,.001)
        for label,score in scores.items():
            v=score[0 if side=='o' else 1]
            players[label+side]=v-(m*v).groupby(team).sum().div(m.groupby(team).sum()).reindex(team).values
    return pd.DataFrame(rows).groupby('game').sum(),players

def report(t):
    rng=np.random.default_rng(42)
    ix=rng.integers(len(t),size=(1500,len(t)))
    for k in ['minutes','box','lineup','blend','quarter','forward','updated','site','split','hybrid']:
        vals=[]
        for side in ['o','d','net']:
            x=t[k+'_'+side].values
            vals.append(round(float(100*x.sum()/t.null.sum()),4))
        print(k,vals)
    print('chance gain %',(100*t[['site_chance','split_chance']].sum()/t.chance_null.sum()).round(4).to_dict())
    for side in ['o','d','net']:
        for ref in [None,'site']:
            x=t['split_'+side].values.copy()
            if ref:x-=t[ref+'_'+side].values
            boot=100*x[ix].sum(1)/t.null.values[ix].sum(1)
            print(side,ref,np.round(np.quantile(boot,[.025,.975]),4))

if __name__=='__main__':
    root=Path(sys.argv[1])
    data=verified(root)
    outputs=[panel(root,k,data) for k in [7,13]]
    t=pd.concat([z[0] for z in outputs])
    assert t.index.is_unique
    for g,_ in outputs:
        print('window %', (100*g[['site_net','quarter_net','hybrid_net','split_net']].sum()/g.null.sum()).round(4).to_dict())
    report(t)
    p=outputs[-1][1]
    for name,mask in [('all',p.minutes>0),('G',p.position=='G'),('F',p.position=='F'),('C',p.position=='C'),
                      ('low',p.minutes<100),('mid',p.minutes.between(100,199)),('high',p.minutes>=200)]:
        z=p[mask&(p.oexp>=10)&(p.dexp>=10)]
        print(name,len(z),[round(float(z['split'+s].corr(z[s+'obs'],method='spearman')),3) for s in 'od'])
