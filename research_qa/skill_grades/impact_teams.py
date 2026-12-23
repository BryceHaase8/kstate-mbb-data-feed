"""Offline, fixed-date team translation of the context candidate."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from impact_roles import extension, rates, load, panel, verified, design
from impact_v4 import games,context
from impact_rapm import center


def snapshots(root,archive):
    past = load(archive)
    prior = past[past.season==2026]
    hist = rates(prior)
    hist['minutes'] = np.log1p(prior.groupby('id').minutes.sum())
    previous = extension(root,None,prior,hist,False)
    data = verified(root)
    result = {}
    def capture(day,box,train,ids,f,scores):
        previous(day,box,train,ids,f,scores)
        minutes = box.groupby('id').minutes.sum().reindex(ids)
        table = pd.DataFrame(index=ids)
        for k in ['site','context']:
            table[[k+'O',k+'D']] = center(scores[k],minutes.values).T
        if day==7:
            a,b,y,w = design(data[data.date.between('2026-12-09','2026-12-13')],ids)
            pred = a@scores['context'][0]-b@scores['context'][1]
            result['scale'] = (w*y)@pred/((w*pred)@pred)
        table['minutes'] = minutes
        table['team'] = box.groupby('id').team.last()
        result[day] = (table, games(box))
        for key in list(scores):
            if key!='split':
                del scores[key]
    for day in [7,13]:
        panel(root,day,data,capture)
    return result


def aggregate(x,keys):
    cols = ['siteO','siteD','contextO','contextD','excess']
    m = x.minutes
    group = [x[k] for k in keys]
    return x[cols].fillna(0).mul(m,axis=0).groupby(group).sum().mul(
        5/m.groupby(group).sum(),axis=0)


def reverse(g,x):
    return x.groupby(g.gameId).transform('sum')-x


def prepare(table,training,logs,lo,hi,major,scale,actual=False):
    assert training.date.max()<lo
    test = logs[logs.date.between(lo,hi)]
    g = games(test)
    g = g[g.team.isin(table.team)&g.opponent.isin(table.team)].copy()
    assert g.groupby('gameId').size().eq(2).all()
    assert g.team.nunique()<=len(table.team.unique()) and g.home.groupby(g.gameId).sum().eq(0).all()
    g['target'] = g.eff-reverse(g,g.eff)
    g['venue'] = 1.5*g.home
    g['meanEff'] = training.eff.mean()
    g['major'] = g.opponent.isin(major)
    g['bothMajor'] = g.major & g.team.isin(major)
    total = table.contextO+table.contextD
    cutoff = total[table.minutes>=200].quantile(.99)
    table = table.copy()
    table['excess'] = (total-cutoff).clip(lower=0)
    elite = table.team[(total>=cutoff)&(table.minutes>=200)]
    g['elite'] = g.team.isin(elite)&~g.opponent.isin(elite)
    if actual:
        rows = test[['id','gameId','team','minutes']].merge(
            table.drop(columns='minutes').reset_index(),on=['id','team'],how='left',validate='m:1')
        agg = aggregate(rows,['gameId','team'])
        g = g.join(agg,on=['gameId','team'])
    else:
        g = g.join(aggregate(table,['team']),on='team')
    adj = context(training)
    g['adjO'] = g.team.map(adj.off).fillna(0)
    g['adjD'] = g.team.map(adj.defense).fillna(0)
    for key in ['context','site','adj']:
        g[key] = g[key+'O']-reverse(g,g[key+'D'])
    g['capped'] = g.context-.5*(g.excess-reverse(g,g.excess))
    g['blend'] = .5*(g.adj+scale*g.context)
    g['neutral'] = 0.
    return g


def forecast(g,key,factor):
    eff = g.meanEff+g.venue+factor*g[key]
    return eff,eff-reverse(g,eff)


def report(g,models):
    print('games',g.gameId.nunique(),'teams',g.team.nunique(),'major games',
          g[g.major].gameId.nunique(),'both',g[g.bothMajor].gameId.nunique(),
          'elite games',g.elite.sum(),'elite teams',g[g.elite].team.nunique())
    errors = {}
    for label,(key,factor) in models.items():
        eff,margin = forecast(g,key,factor)
        error = margin-g.target
        errors[label] = error.pow(2).groupby(g.gameId).mean().values
        def rmse(x):
            return np.sqrt((x*x).mean())
        by = pd.DataFrame(dict(o=eff-g.eff,d=reverse(g,eff-g.eff),m=error)).groupby(g.team).mean()
        print(label,np.round([rmse(eff-g.eff),rmse(error),rmse(by.o),rmse(by.d),rmse(by.m),
              rmse(error[g.major]),rmse(error[g.bothMajor]),error[g.elite].mean(),
              rmse(error[g.elite])],3))
    ix = np.random.default_rng(42).integers(g.gameId.nunique(),size=(3000,g.gameId.nunique()))
    delta = np.sqrt(errors["blend"][ix].mean(1))-np.sqrt(errors["adj"][ix].mean(1))
    print("blend minus adj",np.round(np.quantile(delta,[.025,.975]),3))
    for label in ['site','context','adj','blend','capped']:
        delta = np.sqrt(errors['scaled'][ix].mean(1))-np.sqrt(errors[label][ix].mean(1))
        print('scaled minus',label,np.round(np.quantile(delta,[.025,.975]),3))


def run(root,inputs,conference):
    info = json.loads(conference.read_text())['teams']['2026']
    major = {v['name'] for v in info.values() if v['conference'] in
             ['ACC','Big 12','Big Ten','Big East','SEC']}
    logs = load(root/'public/portal_game_logs_2027')
    early = prepare(*inputs[7],logs,'2026-12-09','2026-12-13',major,inputs['scale'])
    _,venue = forecast(early,'neutral',1)
    x = early.context-reverse(early,early.context)
    slope = x@(early.target-venue)/(x@x)
    print('training games',early.gameId.nunique(),'slopes',inputs['scale'],slope)
    models = {k:(k,1) for k in ['neutral','adj','site','context','blend']}
    models.update(scaled=('context',inputs['scale']),teamfit=('context',slope),
                  capped=('capped',inputs['scale']))
    for actual in [False,True]:
        late = prepare(*inputs[13],logs,'2026-12-14','2026-12-22',major,inputs['scale'],actual)
        print('actual',actual,'major teams',len(major&set(late.team)))
        report(late,models)


if __name__=='__main__':
    root,archive,conference = map(Path,sys.argv[1:])
    run(root,snapshots(root,archive),conference)
