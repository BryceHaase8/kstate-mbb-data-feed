"""Offline destination-conditional forecasts. Inputs are source-season box logs only."""
import sys,json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from impact_v4 import load, games, context, rates
from impact_portability import POWER

BASE = ['mpg','ppg']
TEAM = BASE+['origin','destination']
ROLE = TEAM+['starts','participation','volume','schedule','opponentGap',
             'sourceLoad','sourcePoints','sourceShots','creation','perimeter',
             'rebounding','efficiency','stl','blk','pf','fta','tov','dreb','oreb']
TARGETS = ['minutes','points','shots','production']


def outcomes(x):
    if x.season.nunique()!=1 or x.groupby('id').team.nunique().max()!=1:
        raise ValueError('Requires a single season and unambiguous player teams')
    n = x.groupby('team').gameId.nunique()
    gs = (x.pts+.4*x.fgm-.7*x.fga-.4*(x.fta-x.ftm)+.7*x.oreb+.3*x.dreb+
          x.stl+.7*x.ast+.7*x.blk-.4*x.pf-x.tov)
    raw = x.assign(production=gs,points=x.pts,shots=x.fga+.44*x.fta)
    team = x.groupby('id').team.first()
    z = raw.groupby('id')[TARGETS].sum().div(team.map(n),axis=0)
    return z.assign(team=team)


def profiles(x):
    z = outcomes(x).rename(columns={'team':'src'})
    groups = x.groupby('id')
    games_played = groups.size()
    n = z.src.map(x.groupby('team').gameId.nunique())
    adj = context(games(x))
    rating = adj.off+adj.defense
    f = rates(x)
    f['src'] = z.src
    f['mpg'] = groups.minutes.mean()
    f['ppg'] = groups.pts.mean()
    f['starts'] = groups.started.sum()/n
    f['participation'] = games_played/n
    f['volume'] = np.log1p(groups.minutes.sum())
    f['origin'] = z.src.map(rating)
    opp = x.opponent.map(rating)
    f['schedule'] = (opp*x.minutes).groupby(x.id).sum()/x.minutes.where(opp.notna()).groupby(x.id).sum()
    f['teamSchedule'] = f.src.map(opp.groupby(x.team).mean())
    f['sourceLoad'] = z.minutes
    f['sourcePoints'] = z.points
    f['sourceShots'] = z.shots
    f['creation'] = f.ast
    f['perimeter'] = f.threePa
    f['rebounding'] = f.dreb+f.oreb
    return f,rating


def assign(f,rating,dst):
    z = f.copy()
    z['dst'] = dst
    z['destination'] = z.dst.map(rating)
    z['opponentGap'] = z.destination-z.schedule
    return z


def cohort(source,target,major):
    if source.season.nunique()!=1 or source.season.max()+1!=target.season.min():
        raise ValueError('Expected adjacent seasons')
    f,r = profiles(source)
    y = outcomes(target)
    z = assign(f,r,y.team).join(y[TARGETS],how='inner')
    z = z[z.src!=z.dst].copy()
    z['up'] = ~z.src.isin(major)&z.dst.isin(major)
    z['year'] = target.season.min()
    print('class',z.year.iloc[0],'matched',len(z),'usable',len(z.dropna(subset=ROLE)))
    return z.dropna(subset=ROLE)


def fit(train,cols):
    return make_pipeline(StandardScaler(),Ridge(alpha=50)).fit(train[cols],train[TARGETS])


def predict(model,x,cols):
    result = pd.DataFrame(model.predict(x[cols]),index=x.index,columns=TARGETS)
    result.minutes = result.minutes.clip(0,40)
    result[['shots','points']] = result[['shots','points']].clip(lower=0)
    if not np.isfinite(result.values).all():
        raise ValueError('Nonfinite forecast')
    return result


def evaluate(train,test):
    if train.year.max()>=test.year.min():
        raise ValueError('Destination seasons overlap')
    errors = {}
    for name,cols in [('base',BASE),('team',TEAM),('role',ROLE)]:
        errors[name] = predict(fit(train,cols),test,cols)-test[TARGETS]
    for name,subset in [('all',test),('up',test[test.up]),('limited',test[test.mpg<10])]:
        print(name,len(subset),'programs',subset.dst.nunique())
        for k,e in errors.items():
            d = e.loc[subset.index]
            print(k,np.round(np.sqrt((d*d).mean()).values,3),'bias',np.round(d.mean().values,3))
        # Pair resamples by destination program.
        counts = subset.groupby('dst').size()
        ix = np.random.default_rng(42).integers(len(counts),size=(2000,len(counts)))
        def boot(k):
            ss = errors[k].loc[subset.index].pow(2).groupby(subset.dst).sum()
            return np.sqrt(ss.values[ix].sum(1)/counts.values[ix].sum(1)[:,None])
        print('role-team',np.round(np.quantile(boot('role')-boot('team'),[.025,.975],axis=0),3))


def cut(x,year,partial):
    z = x[x.season==year]
    return z[z.date<=f'{year-1}-12-22'] if partial else z


def project(train,current,destination):
    if current.season.nunique()!=1 or train.year.max()>=current.season.min():
        raise ValueError('Expected historical training classes only')
    f,r = profiles(current)
    if destination not in r:
        raise ValueError('Unknown destination')
    z = f.loc[f.src!=destination].copy()
    fallback = z.schedule.isna()
    z['schedule'] = z.schedule.fillna(z.teamSchedule)
    z = assign(z,r,destination)
    if z[ROLE].isna().any().any():
        raise ValueError('Incomplete destination inputs')
    result = predict(fit(train,ROLE),z,ROLE)
    result['team_schedule_used'] = fallback
    return result


def run(past,current,conf,destination):
    c = json.loads(conf.read_text())['teams']
    for partial in [False,True]:
        print('December cutoff',partial)
        sets = []
        for y in [2023,2024,2025]:
            major = {v['name'] for v in c[str(y)].values() if v['conference'] in POWER}
            sets.append(cohort(cut(past,y,partial),cut(past,y+1,False),major))
        train = pd.concat(sets[:2],ignore_index=True)
        evaluate(train,sets[-1])
    pred = project(pd.concat(sets,ignore_index=True),current,destination)
    print('scenario',destination,len(pred),'fallback',pred.team_schedule_used.sum())


if __name__=='__main__':
    archive,live,conference,destination = sys.argv[1:]
    run(load(Path(archive)),load(Path(live)),Path(conference),destination)
