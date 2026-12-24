"""Research only. Estimate destination competition, role and box-based impact."""
from impact_transfer import (pd,np,sys,json,Path,Ridge,StandardScaler,make_pipeline,
    profiles,assign,load,cut,games,context,rates,ROLE,POWER,TARGETS,fit,predict,outcomes)

STYLE = ['creation','perimeter','rebounding','blk']
DEPTH = ROLE+['overlap','scoringLoad','concentration']
OFF = ['efficiency','ast','tov','oreb','threePa','fta']
DEF = ['dreb','blk','stl','pf']


def competition(z,roster):
    # Scale style differences using only source-season evidence.
    sd = roster[STYLE].std().replace(0,1).fillna(1)
    rows = []
    for team,part in z.groupby('dst'):
        incumbents = roster[roster.src==team]
        if incumbents.empty:
            raise ValueError('Missing destination roster')
        delta = (part[STYLE]/sd).values[:,None,:]-(incumbents[STYLE]/sd).values
        similarity = np.exp(-.25*np.square(delta).sum(2))
        q = pd.DataFrame(index=part.index)
        q['overlap'] = similarity@incumbents.sourceLoad.values
        q['scoringLoad'] = similarity@incumbents.sourceShots.values
        q['concentration'] = (incumbents.sourceLoad/200).pow(2).sum()
        rows.append(q)
    return z.join(pd.concat(rows),validate='1:1')


def slots(rotation):
    if not rotation.index.is_unique or not rotation.between(0,40).all() or rotation.sum()>200:
        raise ValueError('Invalid planned minutes')
    return 200-rotation.sum()


def scenario(f,dst,planned):
    # Only explicit staff allocations are binding. Do not infer departures.
    if not planned.index.isin(f.index).all():
        raise ValueError('Unknown player')
    left = slots(planned)
    if dst not in set(f.src) or planned.empty:
        raise ValueError('Missing scenario inputs')
    roster = f.copy()
    roster.loc[planned.index,'src'] = dst
    part = roster.loc[planned.index].copy()
    part['sourceShots'] *= planned/part.sourceLoad.clip(lower=1)
    part['sourceLoad'] = planned
    remaining = f[(f.src!=dst)&~f.index.isin(planned.index)].assign(dst=dst)
    comparison = pd.concat([part,roster[roster.src!=dst]])
    q = competition(remaining,comparison)
    return q[['overlap','scoringLoad']].assign(available=left,maxMinutes=min(40,left))


def staff_projection(f,rating,dst,planned,train):
    # One candidate at a time. Only a hard minutes limit, no inferred depth penalty.
    out = scenario(f,dst,planned)
    z = assign(f.loc[out.index],rating,dst)
    out = out.join(forecast(train,z,ROLE))
    out['expectedMinutes'] = predict(fit(train,ROLE),z,ROLE).minutes
    out['allocated'] = out[['expectedMinutes','maxMinutes']].min(axis=1)
    out['weighted'] = out.total*out.allocated/40
    return out


def box_models(seasons):
    # Project adjusted team performance onto the minute-weighted sum of box rates.
    panels = []
    for x in seasons:
        r = rates(x)
        m = x.groupby('id').minutes.sum()
        team = x.groupby('id').team.first()
        agg = r.mul(m,axis=0).groupby(team).sum().div(m.groupby(team).sum()/5,axis=0)
        panels.append(agg.join(context(games(x))).dropna())
    data = pd.concat(panels)
    return [make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(data[cols],data[label])
            for cols,label in [(OFF,'off'),(DEF,'defense')]]


def box_value(r,models):
    v = pd.DataFrame(index=r.index)
    for cols,k,model in zip([OFF,DEF],['off','defense'],models):
        # Remove intercept and allocate team centering across five players.
        v[k] = (model.predict(5*r[cols])-model[-1].intercept_)/5
    v['total'] = v.off+v.defense
    return v


def build(source,target,major,models):
    f,r = profiles(source)
    y = outcomes(target)
    z = assign(f,r,y.team).join(y[TARGETS],how='inner')
    z = z[z.src!=z.dst].dropna(subset=ROLE).copy()
    z['up'] = ~z.src.isin(major)&z.dst.isin(major)
    z['year'] = target.season.min()
    return competition(z,f).join(box_value(rates(target),models))


def calibrated(train,test,cols):
    if train.year.max()>=test.year.min():
        raise ValueError('Class overlap')
    # Learn a partially pooled correction using the earlier classes only.
    early = train[train.year==train.year.min()]
    later = train[train.year==train.year.max()]
    if early.year.max()>=later.year.min():
        raise ValueError('Need two historical classes')
    moved = later[later.up]
    errors = predict(fit(early,cols),moved,cols)-moved[TARGETS]
    correction = errors.sum()/(len(errors)+100)
    pred = predict(fit(train,cols),test,cols)
    pred.loc[test.up] -= correction
    pred.minutes = pred.minutes.clip(0,40)
    pred[['points','shots']] = pred[['points','shots']].clip(lower=0)
    return pred


def forecast(train,test,cols):
    targets = ['off','defense']
    model = make_pipeline(StandardScaler(),Ridge(alpha=100))
    model.fit(train[cols],train[targets])
    out = pd.DataFrame(model.predict(test[cols]),index=test.index,columns=targets)
    return out.assign(total=out.off+out.defense)


def evaluate(train,test,prior):
    assert train.year.max()<test.year.min()
    variants = {'role':predict(fit(train,ROLE),test,ROLE),
                'depth':predict(fit(train,DEPTH),test,DEPTH),
                'adjusted':calibrated(train,test,ROLE),
                'joint':calibrated(train,test,DEPTH)}
    moved = test[test.up]
    by = moved.groupby('dst')
    n = by.size()
    ix = np.random.default_rng(24).integers(len(n),size=(2000,len(n)))
    def boot(key):
        sq = (variants[key].loc[moved.index]-moved[TARGETS]).pow(2).groupby(moved.dst).sum()
        return np.sqrt(sq.values[ix].sum(1)/n.values[ix].sum(1)[:,None])
    print('move-up RMSE change',np.quantile(boot('adjusted')-boot('role'),[.025,.975],axis=0).round(3))
    for label,g in [('all',test),('up',test[test.up])]:
        print(label,len(g))
        for k,v in variants.items():
            err = v.loc[g.index]-g[TARGETS]
            print(k,np.round(np.sqrt(err.pow(2).mean()).values,3),np.round(err.mean().values[:2],3))
        for cols in [ROLE,DEPTH]:
            est = forecast(train,g,cols)
            obs = g[est.columns]
            q = est.total.to_frame().join(prior).dropna()
            paired = q.join(g.dst)
            paired = paired[paired.groupby('dst').dst.transform('size')>=2]
            centered = paired[['total','prior']]-paired.groupby('dst')[['total','prior']].transform('mean')
            print('within program',len(centered),round(centered.total.corr(centered.prior),3))
            print('box' ,len(cols),'corr',est.corrwith(obs).round(3).tolist(),
                  'RMSE',(est-obs).pow(2).mean().pow(.5).round(3).tolist(),
                  'V3',len(q),round(q.total.corr(q.prior),3))


def run(past,current,conf,prior_path):
    c = json.loads(conf.read_text())['teams']
    prior = pd.Series({i:s for i,s,q in json.loads(prior_path.read_text())['players'] if q},name='prior')
    models = box_models([cut(past,y,False) for y in [2023,2024,2025]])
    for partial in [False,True]:
        sets = []
        print('December',partial)
        for y in [2023,2024,2025]:
            major = {v['name'] for v in c[str(y)].values() if v['conference'] in POWER}
            sets.append(build(cut(past,y,partial),cut(past,y+1,False),major,models))
        evaluate(pd.concat(sets[:2],ignore_index=True),sets[-1],prior)
    f,r = profiles(current)
    dst = 'Kansas State Wildcats'
    f.schedule = f.schedule.fillna(f.teamSchedule)
    z = competition(assign(f[f.src!=dst],r,dst),f)
    alltrain = pd.concat(sets,ignore_index=True)
    p = forecast(alltrain,z,ROLE)
    # Synthetic capacity test only. No claim about staff plans or return status.
    planned = f[f.src==dst].nlargest(6,'sourceLoad').sourceLoad
    allocated = staff_projection(f,r,dst,planned,alltrain)
    assert allocated.index.equals(p.index) and np.allclose(allocated.total,p.total)
    assert (allocated.allocated+planned.sum()<=200.00001).all()
    print('capacity checks',len(allocated))
    assert np.isfinite(p.values).all() and np.allclose(p.off+p.defense,p.total)
    print('KS scenario',len(p),'total percentiles',p.total.quantile([.05,.5,.95]).round(2).tolist())


if __name__=='__main__':
    a,b,c,d = map(Path,sys.argv[1:])
    run(load(a),load(b),c,d)
