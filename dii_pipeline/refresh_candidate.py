"""Fail-closed incremental refresh for one season. Retain last validated team snapshot."""
import argparse,csv,json
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
from scrape_d2 import ADD,STATS,write_csv
from recover_presto import FILES,read,groups,unique

def intv(x):return None if x in ('',None) else int(x)
def check(old,new,oldp,newp,oldt,newt):
    if new['stats_status']!='validated':return 'source_failed'
    if old['roster_status']=='parsed' and new['roster_status']!='parsed':return 'roster_regression'
    if len(newp)<len(oldp):return 'player_record_count_regression'
    np={x['player_key']:x for x in newp}
    for p in oldp:
        if p['player_key'] not in np:return 'existing_player_missing'
        q=np[p['player_key']]
        for k in ('height_in','weight_lb','class','position'):
            if p.get(k) and not q.get(k):return 'demographic_regression:'+k
        if p['stats_status']=='reported':
            if q['stats_status']!='reported':return 'reported_player_lost'
            for k in STATS:
                a,b=intv(p.get(k)),intv(q.get(k))
                if a is not None and (b is None or b<a):return 'cumulative_player_count_regression:'+k
    if sum(x['stats_status']=='reported' for x in newp)!=int(new['stat_players']):return 'reported_count_mismatch'
    nt={t['side']:t for t in newt};ot={t['side']:t for t in oldt}
    if set(nt)!= {'team','opponents'}:return 'missing_team_totals'
    for side,t in ot.items():
        for k in ['gp']+ADD:
            a,b=intv(t.get(k)),intv(nt[side].get(k))
            if a is not None and (b is None or b<a):return 'cumulative_team_count_regression:'+k
    return 'accepted'

def refresh(base,retry,out,expected=None):
    teams=read(base/'d2_teams.csv');ids={t['team_id'] for t in teams}
    old={k:read(base/k) for k in FILES}
    for k in ('team_id',):unique(teams,k);unique(old[FILES[0]],k)
    unique(old[FILES[1]],'player_key')
    assert {a['team_id'] for a in old[FILES[0]]}==ids
    paths=sorted(retry.glob('retry-*'))
    incoming={k:[r for p in paths for r in read(p/k)] for k in FILES}
    unique(incoming[FILES[0]],'team_id');unique(incoming[FILES[1]],'player_key')
    assert incoming[FILES[0]],'no refresh attempts'
    attempted={a['team_id'] for a in incoming[FILES[0]]}
    if expected is not None and attempted!=expected:raise ValueError(f'incomplete refresh: {len(attempted)}/{len(expected)} expected schools')
    oldg={k:groups(v) for k,v in old.items()};newg={k:groups(v) for k,v in incoming.items()}
    decisions=[]
    for a in incoming[FILES[0]]:
        tid=a['team_id'];assert tid in ids
        original=oldg[FILES[0]][tid][0]
        decision=check(original,a,oldg[FILES[1]].get(tid,[]),newg[FILES[1]].get(tid,[]),oldg[FILES[3]].get(tid,[]),newg[FILES[3]].get(tid,[]))
        if decision=='accepted':
            for k in FILES:oldg[k][tid]=newg[k].get(tid,[])
        decisions.append(dict(team_id=tid,team=a['team'],decision=decision,attempt_status=a['stats_status'],attempt_error=a.get('stats_error',''),attempted_at=datetime.now(timezone.utc).isoformat()))
        print(a['team'],decision,a.get('stats_error',''),flush=True)
    result={k:[x for t in teams for x in oldg[k].get(t['team_id'],[])] for k in FILES}
    unique(result[FILES[1]],'player_key')
    audit=result[FILES[0]];p=[r for r in result[FILES[1]] if r['stats_status']=='reported']
    previous=json.loads((base/'summary.json').read_text())
    n=sum(a['stats_status']=='validated' for a in audit)
    assert n>=previous['validated'] and len(p)>=previous['reported_players']
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'d2_teams.csv',teams)
    for k,v in result.items():write_csv(out/k,v)
    write_csv(out/'refresh_decisions.csv',decisions)
    s=dict(directory_teams=len(teams),validated=n,reported_players=len(p),roster_only=len(result[FILES[1]])-len(p),roster_pages=sum(a['roster_status']=='parsed' for a in audit),split_players_gp_gs_unverified=sum(r.get('gp_gs_status')=='split_rows_unverified' for r in p),refresh_attempted=len(decisions),refresh_accepted=sum(d['decision']=='accepted' for d in decisions),refresh_held=sum(d['decision']!='accepted' for d in decisions))
    for field in ('height_in','position','class','weight_lb'):s[field+'_count']=sum(bool(r.get(field)) for r in p)
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    print(json.dumps(s,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--expected-directory',type=Path);a=p.parse_args();refresh(a.baseline,a.retry,a.out,{r['team_id'] for r in read(a.expected_directory)} if a.expected_directory else None)
