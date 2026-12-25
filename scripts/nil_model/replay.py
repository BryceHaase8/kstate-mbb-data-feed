"""Restated V6 series from dated game evidence. Never overwrite recorded quotes."""
from pathlib import Path
import json, sys, datetime as dt, collections
import calibration_v60 as v
import d1_box_evidence as evidence
import numpy as np

def require(ok, why):
    if not ok: raise ValueError(why)

def reconcile(season, rows, teams):
    # A missing zero-stat appearance must not discard the entire season.
    # Never fabricate GP. Use observed logs only when all counted totals agree.
    if not rows or len(rows)>season['gp']:return False
    if len(rows)<season['gp'] and sum(r[9] for r in rows)!=season['minutes']:return False
    return evidence.aggregate(dict(season,gp=len(rows)),rows,teams)[0] is not None

def run(public,past,out):
    s=public/'stock_watch'
    logs=public/'portal_game_logs_2027'
    meta=v.load(logs/'manifest.json')
    facts=v.load(public/'portal_factual_data.json')
    day=meta['generatedAt'][:10]
    require(meta['season']==2027 and day==facts['generatedAt'][:10] and meta['latestGameDate']<=day,'Mismatched input dates')
    manifest=v.load(s/'manifest_2027.json')
    dates=manifest['dates']
    require(dates==sorted(set(dates)) and dates[-1]==day and dates[0]=='2026-11-02','Waiting for daily quote')
    def prices(name):return v.load(s/(name+'.json'))['byESPNId']
    opening=prices('preseason_2027')
    start={k:manifest['baselineAsOf'] for k in opening}
    for k,r in (prices('late_entrant_baselines_2027')|prices('opening_price_corrections_2027')).items():
        start[k]=r['effectiveDate']
        opening[k]=r['value']
    reviewed={}
    for path in sorted(s.glob('international_wave*_approved_pending_publish.json')):
        reviewed.update(v.load(path)['byESPNId'])
    require(len(reviewed)==17 and reviewed['5462456']==400000 and reviewed.keys()<=opening.keys(),'International anchors')
    opening.update(reviewed)
    anchors=prices('v4_preseason_2027_candidate')
    require(len(anchors)==3052,'Missing training labels')
    archive=v.load(public/'nil_estimation_model_2027.json')
    require(archive['generatedAt'][:10]==day,'Missing quote')
    # Some returning players had a published archived opening outside the original roster.
    first=prices('2026-11')
    for k,r in archive['byESPNId'].items():
        if k in facts['players'] and facts['players'][k]['latest']['season']==2027 and k not in opening and r.get('preseason') and first.get(k,[None])[0]==r['preseason']:
            opening[k]=r['preseason']
            start[k]=manifest['baselineAsOf']
    methods=v.load(s/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    def source(k):
        if k in reviewed:return 'ranked'
        if k in anchors:return 'v4'
        kind=archive['byESPNId'].get(k,{}).get('anchorType')
        if kind=='FRESHMAN_HS':return 'school' if methods.get(k,'').startswith('UNRANKED') else 'ranked'
        if kind in ('LEGACY_MODEL_PRESEASON_PRESERVED','V4_OR_ARCHIVED_ESPN'):return 'legacy'
        if kind in ('SITE_UNMODELED_PROVISIONAL_50000','V4_TEAM_COHORT_PROXY_NO_STATS'):return 'school'
        return 'ranked'
    people={k:evidence.current_season(p) for k,p in facts['players'].items()}
    people={k:p for k,p in people.items() if p}
    teams={evidence.norm(p['team']) for p in people.values()}
    events=collections.defaultdict(list)
    raw={}
    for j in range(128):
        file=v.load(logs/f'games_{j:03}.json')
        require(file['fields']==evidence.FIELDS and file['shard']==j and file['season']==2027,'Shard')
        for k,rows in file['players'].items():
            require(int(k)%128==j and k not in raw,'ID')
            raw[k]=[r for r in rows if r[0]==2027]
            for r in raw[k]:
                require(r[2]<=meta['latestGameDate'],'Future game')
                events[r[2]].append((k,r))
    eligible={k for k,p in people.items() if k in opening and reconcile(p,raw.get(k),teams)}
    require(len(eligible)>4500,'Evidence incomplete')
    recovered=sum(len(raw[k])<people[k]['gp'] for k in eligible)
    train=v.features(past,2026,'2025-12-16')[0]
    old=v.previous(past,2027).join(v.historical(past,anchors),how='outer')
    series={k:[] for k in opening}
    last=dict(opening)
    rs=collections.defaultdict(list)
    ts=collections.defaultdict(dict)
    def observed(*args):return rs,ts
    # Reuse the production feature functions with only games through the cutoff.
    import calibration_v55 as base
    original=base.games
    pending=iter(sorted(events))
    date=next(pending,None)
    played=set()
    updates=collections.Counter()
    try:
        base.games=observed
        for cutoff in dates:
            changed=set()
            while date and date<=cutoff:
                for k,r in events[date]:
                    ts[r[3]][r[1]]=(r[4],r[6]-r[7])
                    if r[9]>0:
                        rs[k,r[3]].append(r)
                        if evidence.norm(r[4]) in teams:changed.add(k)
                date=next(pending,None)
            played.update(changed)
            changed.update(k for k in played if start.get(k)==cutoff)
            ids={k for k in changed&eligible if start[k]<=cutoff}
            if ids:
                f=v.features(logs,2027,cutoff)[0]
                x=f.loc[f.index.isin(ids)].copy()
                if len(x):
                    x=x.join(recent(rs,x)).join(old)
                    x['role']=v.classify(x)
                    x['opening']=[opening[k] for k in x.index]
                    x['stock']=x.opening
                    x['source']=[source(k) for k in x.index]
                    x['active']=True
                    x['group']='other'
                    x['proven']=x.source.isin(['legacy','v4']) & (x.old_mpg-x.mpg>=5) & (x['last']<=x.old_mpg-4) & (x.old_pct>=.75)
                    q=v.project(x,*v.predict(train,x,anchors))
                    for k,value in q.market.items():
                        last[k]=int(value)
                        updates[k]+=1
            for k in opening:series[k].append(last[k] if cutoff>=start[k] else None)
    finally:base.games=original
    # Do not present unverifiable histories as reconstructed estimates.
    held=sorted(k for k in opening if k in people and not updates[k])
    missing=sorted(people.keys()-opening.keys())
    for k in held:
        price=archive['byESPNId'].get(k,{}).get('value')
        if price and k not in reviewed:last[k]=price
        del series[k]
    require(len(updates)>4500 and date is None,'Replay coverage')
    doc=dict(version='V6-replay-1',season=2027,asOf=day,through=meta['latestGameDate'],dates=dates,opening=opening,start=start,prices=last,series=series,held=held,missing=missing)
    for k,a in series.items():
        require(len(a)==len(dates) and a[-1]==last[k] and all(z is None or 5000<=z<=20000000 for z in a),'Price range')
    out.write_text(json.dumps(doc,separators=(',',':'),allow_nan=False))
    print('dates, updated, recovered, held, unmatched, Savkov',len(dates),len(updates),recovered,len(held),len(missing),last['5462456'])

def recent(rs,x):
    rows={}
    for (k,t),games in rs.items():
        if k not in x.index:continue
        mins=[r[9] for r in sorted(games,key=lambda r:(r[2],r[1]))]
        rows[k]=dict(last=np.mean(mins[-5:]),regular=sum(m>=18 for m in mins[-5:]),total=sum(mins))
    return v.pd.DataFrame.from_dict(rows,orient='index')

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
