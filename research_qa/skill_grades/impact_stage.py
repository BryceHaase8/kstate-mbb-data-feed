"""Private staging only. Never publish player rows from this script."""
from impact_destination import (np,pd,sys,json,Path,cut,build,box_models,ROLE,POWER,
    forecast,profiles,assign,load,rates)
from impact_roles import extension
from impact_player import verified,design,fit,split_total
from impact_rapm import center
from datetime import date
import os,tempfile

SCALE = 1.4389030042660025
KSU = 'Kansas State Wildcats'


def current_scores(root,data,logs,past):
    ids = pd.Index(sorted(logs.id.unique()))
    f = rates(logs).reindex(ids)
    team = logs.groupby('id').team.last()
    m = logs.groupby('id').minutes.sum()
    f.insert(0,'load',m/team.map(logs.groupby('team').gameId.nunique()))
    f = ((f-f.mean())/f.std()).clip(-4,4)
    nov = logs[logs.date<='2026-11-22']
    ef = rates(nov)
    ef.insert(0,'load',nov.groupby('id').minutes.sum()/nov.groupby('id').team.last().map(nov.groupby('team').gameId.nunique()))
    ef = ((ef-ef.mean())/ef.std()).clip(-4,4).reindex(ids).fillna(0)
    scores = fit(*design(data,ids),f.values,(*design(data[data.date>'2026-11-22'],ids),ef.values))
    site = pd.read_json(root/'v300.json',dtype={'id':str}).set_index('id').reindex(ids)
    if not site['min'].eq(m).all() or not site.team.eq(team).all():
        raise ValueError('V3 and active logs disagree')
    scores['split'] = split_total(site.val.values,*scores['quarter'])
    prior = past[past.season==2026]
    hist = rates(prior)
    hist['minutes'] = np.log1p(prior.groupby('id').minutes.sum())
    extension(root,None,prior,hist,False)(0,logs,data,ids,f,scores)
    values = center(scores['context'],m.values)*SCALE
    return pd.DataFrame(dict(off=values[0],defense=values[1],total=values.sum(0),minutes=m,team=team))


def training(past,conf,partial):
    models = box_models([cut(past,y,False) for y in [2023,2024,2025]])
    sets = []
    for y in [2023,2024,2025]:
        major = {v['name'] for v in conf[str(y)].values() if v['conference'] in POWER}
        sets.append(build(cut(past,y,partial),cut(past,y+1,False),major,models))
    return pd.concat(sets,ignore_index=True)


def validate(root,logs,data,past,conf):
    train = training(past,conf,False)
    f,r = profiles(cut(past,2026,False))
    dst = logs.groupby('id').team.last()
    z = assign(f,r,dst).dropna(subset=ROLE)
    z = z[z.src!=z.dst]
    pred = forecast(train,z,ROLE)
    ids = pd.Index(sorted(logs.id.unique()))
    prior = pd.Series({i:v for i,v,q in json.loads((root/'prior.json').read_text())['players'] if q})
    v = prior.reindex(ids).fillna(0).values*.5
    a,b,y,w = design(data,ids)
    # Remove other players' preseason effects while leaving the focal player's own
    # offense and defense out of the adjustment, including the cross term.
    res = y-a@v+b@v
    ea,eb = a.power(2).T@w,b.power(2).T@w
    cross = a.multiply(b).T@w
    observed = pd.DataFrame(dict(off=(a.T@(w*res)+v*(ea-cross))/np.maximum(ea,1),
        defense=(-b.T@(w*res)+v*(eb-cross))/np.maximum(eb,1),exp=np.minimum(ea,eb)),index=ids)
    observed['total'] = observed.off+observed.defense
    observed['raw'] = (a.T@(w*y))/np.maximum(ea,1)-(b.T@(w*y))/np.maximum(eb,1)
    major = {v['name'] for v in conf['2026'].values() if v['conference'] in POWER}
    joined = z[['src','dst']].join(observed).join(pred.add_prefix('p_'))
    joined = joined[joined.exp>=50]
    for label,g in [('all',joined),('up',joined[~joined.src.isin(major)&joined.dst.isin(major)])]:
        multi = g[g.groupby('dst').dst.transform('size')>=2]
        cols = ['p_total','total']
        within = multi[cols]-multi.groupby('dst')[cols].transform('mean')
        print('lineups',label,len(g),[round(g[k].corr(g['p_'+k]),4) for k in ['off','defense','total']],
              'within',len(multi),round(within.p_total.corr(within.total),4))
        print('unadjusted',label,round(g.p_total.corr(g.raw),4))
    return z.join(pred.add_prefix('pre_'))


def stage(path,doc):
    if doc.get('status')!='research-only' or not doc['players']:
        raise ValueError('Unsafe or empty staging file')
    if path.exists():
        prev = json.loads(path.read_text())
        if prev['through']>doc['through'] or len(doc['players'])<.98*len(prev['players']):
            raise ValueError('Stale or incomplete release')
    payload = json.dumps(doc,allow_nan=False,separators=(',',':'))
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
        f.write(payload)
    os.replace(f.name,path)


def run(root,past,conf,syn,check):
    logs = load(root/'public/portal_game_logs_2027')
    data = verified(root)
    meta = json.loads((root/'public/portal_game_logs_2027/manifest.json').read_text())
    through = logs.date.max()
    if (through!=meta['latestGameDate'] or logs.id.nunique()!=meta['playersWithGames']
        or data.date.max()!=through or not 0<=(date.fromisoformat(through)-date.fromisoformat(syn)).days<=3):
        raise ValueError('Feed freshness or coverage failure')
    for key in ['off','def']:
        rows = json.loads((root/f'{key}00.json').read_text())
        if len({r[0] for r in rows}&set(logs.id)) < .85*logs.id.nunique():
            raise ValueError('Incomplete Synergy coverage')
    print('verified' ,data.gameId.nunique(),'post22',data[data.date>'2026-12-22'].gameId.nunique())
    transfers = validate(root,logs,data,past,conf) if check else None
    current = current_scores(root,data,logs,past)
    train = training(past,conf,True)
    f,r = profiles(logs)
    f.schedule = f.schedule.fillna(f.teamSchedule)
    p = forecast(train,assign(f[f.src!=KSU],r,KSU),ROLE)
    info = json.loads((root/'f00.json').read_text())['players']
    rows = {}
    def parts(x):
        o,d = round(x.off,2),round(x.defense,2)
        return [o,d,round(o+d,2)]
    for i,x in current.iterrows():
        t = info[i]['latest']
        if t['team']!=x.team or t['season']!=2027:
            raise ValueError('Team mismatch')
        rows[i+':'+str(t['teamId'])] = [parts(x),parts(p.loc[i]) if i in p.index else None]
    if check:
        q = current.join(p.total.rename('ks'))
        q['name'] = [info[i]['latest']['name'] for i in q.index]
        print('KS arrivals',q.join(transfers.pre_total).loc[q.team==KSU,['name','pre_total','total']].dropna().nlargest(4,'total').round(2).to_string(index=False))
        low = q[q.minutes<100]
        print('low extremes',len(low[low.total.abs()>=5]),low.loc[low.total.abs().idxmax(),['minutes','off','defense','total']].to_dict())
        print('small',len(q[q.minutes<100]),q[q.minutes<100].total.abs().max())
        for group in [q[q.team==KSU],q,q.loc[q.index.intersection(transfers.index)]]:
            print(group[group.minutes>=200].nlargest(3,'total').round(2).to_string(index=False))
    stage(root/'impact-shadow.json',dict(schema=1,season=2027,through=through,synergySnapshot=syn,
          status='research-only',destination=KSU,fields=['currentContext','destinationBoxProxy'],
          components=['offense','defense','total'],players=rows))


if __name__=='__main__':
    root,archive,conference,syn = sys.argv[1:5]
    run(Path(root),load(Path(archive)),json.loads(Path(conference).read_text())['teams'],syn,'--review' in sys.argv)
