"""Offline Synergy and lineup ablations. No price, grade or production writes."""
from impact_player import panel,verified,design,Path,np,pd,sys,Ridge
from impact_v4 import load,rates
import json

def shrink(n,v,team,k=50):
    # Peer mean excludes self and shrinks toward matching national report.
    n=n.where(v.notna(),0.)
    v=v.fillna(0.)
    total=(v*n).sum()
    peers=((v*n).groupby(team).transform('sum')-v*n)
    volume=n.groupby(team).transform('sum')-n
    national=(total-n*v)/(n.sum()-n).clip(lower=1)
    return (v-(peers+80*national)/(volume+80))*n/(n+k)

def signals(root,day,ids,minutes):
    rows=pd.DataFrame(json.loads((root/f'def{day:02}.json').read_text()),
          columns=['id','team','group','n','ppc','rim','turnover','foul'])
    assert not rows.duplicated(['id','group']).any() and (rows.n>=0).all()
    info=json.loads((root/f'f{day:02}.json').read_text())['players']
    current={i:str(v['latest']['teamId']) for i,v in info.items() if v['latest']['season']==2027}
    rows=rows[rows.id.isin(ids)&(rows.team==rows.id.map(current))].copy()
    groups={'actions':{},'assignment':{},'usage':{}}
    for role,x in rows.groupby('group'):
        x=x.set_index('id')
        kind='assignment' if role in ('guard','wing','big') else 'actions'
        groups['usage'][role]=x.n/(minutes.reindex(x.index)+100)
        for metric in ['ppc','rim','turnover','foul']:
            z=shrink(x.n,x[metric],x.team)
            groups[kind][role+'_'+metric]=z
    print('Synergy coverage',rows.loc[rows.n>0,'id'].nunique(),len(ids))
    return {k:pd.DataFrame(v).reindex(ids).fillna(0) for k,v in groups.items()}

def regular(x):
    return ((x-x.mean())/x.std().replace(0,1)).clip(-3,3).fillna(0).values

def difficulty(a,b,w,threat):
    # Defensive exposure to better offensive groups than the average in this game.
    return (b.T@(w*(a@threat)))/(b.power(2).T@w+120)

def residual_usage(usage,minutes,position):
    # Compare like workloads. Do not treat missing reports as zero defense.
    pos=pd.get_dummies(position.fillna('unknown'),dtype=float)
    m=minutes/(minutes+100)
    controls=pd.concat([pos,pos.mul(m,axis=0),pos.mul(m*m,axis=0)],axis=1)
    result={}
    for key,v in usage.items():
        use=v>0
        c=controls.loc[use].values
        y=v[use]
        result[key]=y-c@np.linalg.lstsq(c,y.values,rcond=None)[0]
    return pd.DataFrame(result).reindex(usage.index).fillna(0)

def experiment(root,past):
    def add(day,box,train,ids,f,scores):
        minutes=box.groupby('id').minutes.sum()
        groups=signals(root,day,ids,minutes)
        a,b,y,w=design(train,ids)
        hist=past.reindex(ids)
        h=regular(hist)
        # Joint score trained from box and historical player evidence without any V3 input.
        def joint(z):
            x=np.column_stack([a@z,-(b@z)])
            m=Ridge(alpha=20000,fit_intercept=False).fit(x,y,sample_weight=w)
            return .25*m.coef_.reshape(2,-1)@z.T
        independent=joint(np.column_stack([f.values,h]))
        scores['independent']=independent
        threat=f.pts.to_numpy()+.5*f.ast.to_numpy()+.5*f.efficiency.to_numpy()
        difficulty_score=difficulty(a,b,w,threat)
        groups['opponents']=pd.DataFrame({'threat':difficulty_score},index=ids)
        groups['synergy']=pd.concat([groups[k] for k in ['actions','assignment','usage']],axis=1)
        groups['all']=pd.concat([groups['synergy'],groups['opponents']],axis=1)
        info=json.loads((root/f'f{day:02}.json').read_text())['players']
        position=pd.Series({i:info.get(i,{}).get('latest',{}).get('position') for i in ids})
        groups['residual']=residual_usage(groups['usage'],minutes,position)
        # One-point defensive tilt per SD of stabilized drive containment.
        drives=groups['actions']
        contain=-regular((drives.drive_rim+drives.drive_foul).to_frame()).ravel()
        scores['contain']=scores['split']+np.stack([np.zeros_like(contain),contain])
        for name,g in groups.items():
            z=regular(g)
            for tag,base in [('split',scores['split']),('free',independent)]:
                residual=y-a@base[0]+b@base[1]
                m=Ridge(alpha=20000*z.shape[1],fit_intercept=False).fit(-(b@z),residual,sample_weight=w)
                adj=.25*z@m.coef_
                scores[tag+'_'+name]=base+np.stack([np.zeros_like(adj),adj])
    return add

def run(root,archive):
    past=load(archive)
    prior=past[past.season==2026]
    assert prior.date.max()<'2026-10-01'
    hist=rates(prior)
    hist['minutes']=np.log1p(prior.groupby('id').minutes.sum())
    extension=experiment(root,hist)
    data=verified(root)
    outputs=[panel(root,day,data,extension) for day in [7,13]]
    frames=[v[0] for v in outputs]
    players=outputs[-1][1]
    t=pd.concat(frames)
    assert t.index.is_unique
    print('total',len(t),t.weight.sum())
    rng=np.random.default_rng(42)
    ix=rng.integers(len(t),size=(2000,len(t)))
    for key in ['site','split','independent','contain']+[p+'_'+k for p in ['split','free'] for k in ['actions','assignment','usage','opponents','synergy','all','residual']]:
        diff=t[key+'_net']-t.split_net
        boot=100*diff.values[ix].sum(1)/t.null.values[ix].sum(1)
        vals=[100*frame[key+'_net'].sum()/frame.null.sum() for frame in frames+[t]]
        print(key,np.round(vals+[100*t[key+'_d'].sum()/t.null.sum(),100*t[key+'_chance'].sum()/t.chance_null.sum()],4),np.quantile(boot,[.025,.975]).round(4))
    outcomes(root,players)
    return t

def outcomes(root,players):
    def read(day):
        z=pd.DataFrame(json.loads((root/f'def{day}.json').read_text()),
          columns=['id','team','group','n','ppc','rim','turnover','foul'])
        return z[z.group=='drive'].set_index(['id','team'])
    a=read(13)
    b=read(21).reindex(a.index)
    counts=b.n-a.n
    # Rounded cumulative percentages, separate snapshots. Exclude impossible deltas.
    events=sum((b[k]*b.n/100).round()-(a[k]*a.n/100).round() for k in ['rim','foul'])
    mask=counts.ge(5)&events.between(0,counts)
    z=pd.DataFrame(dict(w=counts[mask],events=events[mask])).reset_index().set_index('id')
    z=z.join(players[['splitd','split_usaged','split_residuald','split_actionsd','independentd','containd']]).dropna()
    info=json.loads((root/'f13.json').read_text())['players']
    z=z[z.team.eq(z.index.map({i:str(t['latest']['teamId']) for i,t in info.items()}))].copy()
    z['early_drive']=(-((a.rim+a.foul).fillna(0)/100-.5)*a.n/(a.n+50)).droplevel('team')
    z=z[z.groupby('team').w.transform('size')>=2]
    def centered(x):
        return x-(x*z.w).groupby(z.team).transform('sum')/z.groupby('team').w.transform('sum')
    y=centered(-z.events/z.w)
    print('subsequent drives',len(z),z.w.sum())
    for key in z.columns[3:]:
        x=centered(z[key])
        corr=lambda g: round(float((g.x*g.y*g.w).sum()/np.sqrt((g.x**2*g.w).sum()*(g.y**2*g.w).sum())),4)
        c=pd.DataFrame(dict(x=x,y=y,w=z.w,role=players.position.reindex(z.index)))
        print(key,corr(c),[(k,len(v),corr(v)) for k,v in c.groupby('role') if len(v)>50])

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
