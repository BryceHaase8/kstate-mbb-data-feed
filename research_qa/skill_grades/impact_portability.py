"""Offline availability and transfer diagnostics. No injury assumptions."""
from impact_player import verified,design
from impact_teams import snapshots, load, games, context, reverse, np, pd, json, sys, Path
from sklearn.model_selection import GroupKFold
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

POWER = {'ACC','Big Ten','Big 12','SEC','Big East'}


def rotation(minutes,values):
    return 5*(minutes@values)/minutes.sum()


def changes(m,v):
    # Last row is held out. DNP means no positive minutes in a team box.
    hist = m[:-1]
    norm = hist.mean(0)
    base = rotation(norm,v)
    recent = rotation(hist[-3:].mean(0),v)
    missing = (norm>=18)&(hist[-1]==0)
    kept = norm*(~missing)
    predicted = rotation(kept,v) if kept.sum() else base
    out = (norm>=18)&(m[-1]==0)
    valuable = (norm>=18)&(v>base/5+2)
    return [recent-base,predicted-base,missing.sum(),(missing&out).sum(),
            (valuable&out).any(),valuable.any(),rotation(m[-1],v)-base]


def availability(logs,values,start,end,min_games):
    history = logs[logs.date<start]
    train = games(history)
    adj = context(train)
    g = games(logs[logs.date.between(start,end)])
    g = g[g.team.isin(adj.index)&g.opponent.isin(adj.index)].copy()
    g['baseline'] = 1.5*g.home+g.team.map(adj.off)-g.opponent.map(adj.defense)
    g['resid'] = g.eff-g.baseline-reverse(g,g.eff-g.baseline)
    records = []
    for team,x in logs[logs.date<=end].groupby('team'):
        t = x.pivot_table(index=['date','gameId'],columns='id',values='minutes',fill_value=0)
        t = t[t.sum(axis=1).between(190,300)].sort_index()
        v = values.reindex(t.columns).fillna(0).values
        for j,(date,gid) in enumerate(t.index):
            if date<start or j<min_games or t.index[j-1][0]>=date:
                continue
            records.append([team,gid,*changes(t.iloc[:j+1].values,v)])
    z = pd.DataFrame(records,columns='team gameId recent absent flagged correct missed eligible realized'.split())
    g = g.merge(z,on=['team','gameId'],validate='1:1')
    g = g[g.groupby('gameId').gameId.transform('size')==2]
    print('availability',start,g.gameId.nunique(),g.flagged.sum(),g.correct.sum())
    error = {}
    for k in ['baseline','recent','absent','realized']:
        delta = 0 if k=='baseline' else g[k]-reverse(g,g[k])
        error[k] = (g.resid-delta).pow(2).groupby(g.gameId).mean()
    e = pd.DataFrame(error)
    print('margin RMSE',np.sqrt(e.mean()).round(3).to_dict())
    print('flagged games',len(e.loc[g[g.flagged>0].gameId.unique()]),
          np.sqrt(e.loc[g[g.flagged>0].gameId.unique()].mean()).round(3).to_dict())
    # Match each team to its own games with all valuable regulars present.
    p = g[g.eligible].groupby(['team','missed']).resid.mean().unstack().dropna()
    print('paired teams',len(p),'missed minus present',round((p[True]-p[False]).mean(),2))
    ix = np.random.default_rng(42).integers(len(e),size=(3000,len(e)))
    for key in ['recent','absent']:
        def rmse(col):
            return np.sqrt(e[col].values[ix].mean(1))
        print(key,'difference interval',np.round(np.quantile(rmse(key)-rmse('baseline'),[.025,.975]),3))
    return e


def transfer_data(root,logs,conference):
    teams = json.loads(conference.read_text())['teams']['2026']
    people = json.loads((root/'current.json').read_text())['players']
    prior = {i:v for i,v,q in json.loads((root/'prior.json').read_text())['players'] if q}
    counts = logs.groupby('team').gameId.nunique()
    rows = []
    for i,v in prior.items():
        s = {a['season']:a for a in people.get(i,{}).get('seasons',[])}
        if not {2026,2027}<=s.keys():
            continue
        a,b = s[2026],s[2027]
        src,dst = str(a['teamId']),str(b['teamId'])
        if src not in teams or dst not in teams or b['team'] not in counts or not b['minutes']:
            continue
        tier = ('H' if teams[src]['conference'] in POWER else 'L')+('H' if teams[dst]['conference'] in POWER else 'L')
        rows.append([i,src,dst,tier,v,a['mpg'],a['ppg'],teams[src]['rating'],teams[dst]['rating'],
                     b['minutes']/counts[b['team']],b['pts']/counts[b['team']],b['mpg'],b['ppg']])
    return pd.DataFrame(rows,columns='id src dst tier prior mpg ppg origin destination minutes points newmpg newppg'.split()).dropna()


def transfers(t):
    x = t[t.src!=t.dst].copy()
    for target in ['minutes','points']:
        for name,cols in [('role',['mpg','ppg']),('basic',['mpg','ppg','origin','destination']),
                          ('impact',['mpg','ppg','origin','destination','prior'])]:
            pred = pd.Series(index=x.index,dtype=float)
            for tr,te in GroupKFold(5).split(x,groups=x.dst):
                train,test = x.iloc[tr],x.iloc[te]
                assert set(train.dst).isdisjoint(test.dst)
                model = make_pipeline(StandardScaler(),Ridge(alpha=10))
                model.fit(train[cols],train[target])
                pred.loc[test.index] = model.predict(test[cols])
            x[target+name] = (pred-x[target])**2
    for key,g in [('all',x),*x.groupby('tier')]:
        print(key,len(g),'mpg ppg change',round((g.newmpg-g.mpg).mean(),2),
              round((g.newppg-g.ppg).mean(),2),'correlations',
              np.round([g.prior.corr(g[k]) for k in ['minutes','points']],3),
              'RMSE',np.round(np.sqrt(g[['minutesrole','minutesbasic','minutesimpact','pointsrole','pointsbasic','pointsimpact']].mean()).values,3))


def lineup_check(root,t):
    # Later teammate-relative performance, independent of prior-season V3.
    g = verified(root)
    ids = pd.Index(t.id)
    a,b,y,w = design(g,ids)
    exposure = np.minimum(a.power(2).T@w,b.power(2).T@w)
    obs = (a.T@(w*y))/np.maximum(a.power(2).T@w,1)-(b.T@(w*y))/np.maximum(b.power(2).T@w,1)
    x = t.assign(obs=obs,exposure=exposure)
    x = x[(x.src!=x.dst)&(x.exposure>=50)]
    for key,z in [('all',x),*x.groupby('tier')]:
        if len(z)>=30:
            print('lineup',key,len(z),round(z.prior.corr(z.obs),3))


def run(root,inputs,conference):
    logs = load(root/'public/portal_game_logs_2027')
    assert logs.date.max()<='2026-12-22'
    prior = pd.Series({i:v for i,v,q in json.loads((root/'prior.json').read_text())['players'] if q})
    availability(logs,prior,'2026-11-23','2026-12-07',4)
    table = inputs[13][0]
    availability(logs,(table.contextO+table.contextD)*inputs['scale'],'2026-12-14','2026-12-22',6)
    t = transfer_data(root,logs,conference)
    transfers(t)
    lineup_check(root,t)


if __name__=='__main__':
    root,archive,conference = map(Path,sys.argv[1:])
    run(root,snapshots(root,archive),conference)
