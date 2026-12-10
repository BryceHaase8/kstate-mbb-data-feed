"""Preserve Run 3 and merge only validated targeted recoveries."""
import argparse,csv,json,hashlib
from pathlib import Path
from collections import Counter
from scrape_d2 import write_csv

FILES=('d2_data_quality.csv','d2_player_season_stats.csv','d2_rosters.csv','d2_team_totals.csv')
def read(p):
    if not p.exists():return []
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def groups(rows):
    out={}
    for r in rows:out.setdefault(r['team_id'],[]).append(r)
    return out
def unique(rows,key):
    values=[r[key] for r in rows]
    if len(values)!=len(set(values)):raise ValueError('duplicate '+key)
def baseline(p):
    teams=read(p/'d2_teams.csv')
    data={k:read(p/k) for k in FILES}
    audit=data[FILES[0]];players=data[FILES[1]]
    unique(teams,'team_id');unique(audit,'team_id');unique(players,'player_key')
    assert len(teams)==len(audit)==298
    assert {t['team_id'] for t in teams}=={r['team_id'] for r in audit}
    assert sum(r['stats_status']=='validated' for r in audit)==275
    assert sum(r['roster_status']=='parsed' for r in audit)==280
    assert sum(r['stats_status']=='reported' for r in players)==3988
    assert len(players)==4668
    return teams,data
def prepare(p,out):
    teams,data=baseline(p)
    audit=data[FILES[0]]
    overrides={r['team_id'] for r in read(Path('overrides.csv'))}
    targets={r['team_id'] for r in audit if r['stats_status']!='validated' and r['team_id'] in {'510','1460'}}
    selected=[t for t in teams if t['team_id'] in targets]
    assert selected and len(selected)<58
    write_csv(out,selected)
    print(f'Targeting {len(selected)} schools, leaving all validated schools untouched.')
    for t in selected: print(t['team_id'],t['team'])
def merge(base,retry,out):
    teams,old=baseline(base)
    paths=sorted(retry.glob('retry-*'))
    new={k:[r for p in paths for r in read(p/k)] for k in FILES}
    unique(new[FILES[0]],'team_id')
    unique(new[FILES[1]],'player_key')
    original={r['team_id']:r for r in old[FILES[0]]}
    fresh={r['team_id']:r for r in new[FILES[0]]}
    for tid in fresh:
        assert tid in original and original[tid]['stats_status']!='validated'
    merged={k:groups(v) for k,v in old.items()}
    replacements=[]
    for tid,r in fresh.items():
        o=original[tid]
        # Never throw away a previously parsed roster when the retry could
        # not retrieve it. Keep candidate stats in the raw retry artifact.
        preserve_roster=o['roster_status']=='parsed' and r['roster_status']!='parsed'
        stats_ok=r['stats_status']=='validated'
        roster_gain=o['roster_status']!='parsed' and r['roster_status']=='parsed'
        if preserve_roster or not (stats_ok or roster_gain):continue
        for k in FILES:
            incoming=[x for x in new[k] if x['team_id']==tid]
            if k==FILES[1] and stats_ok:
                assert sum(x['stats_status']=='reported' for x in incoming)==int(r['stat_players'])
            if k==FILES[3] and stats_ok:
                assert any(x['side']=='team' for x in incoming)
            merged[k][tid]=incoming
        replacements.append(tid)
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'d2_teams.csv',teams)
    result={k:[x for t in teams for x in merged[k].get(t['team_id'],[])] for k in FILES}
    unique(result[FILES[0]],'team_id');unique(result[FILES[1]],'player_key')
    for tid,o in original.items():
        if o['stats_status']=='validated':
            for k in FILES:
                assert merged[k].get(tid,[])==groups(old[k]).get(tid,[]),'baseline regression'
    for k,v in result.items():write_csv(out/k,v)
    audit=result[FILES[0]];p=[r for r in result[FILES[1]] if r['stats_status']=='reported']
    n=sum(r['stats_status']=='validated' for r in audit)
    s=dict(baseline_run=47920141098,directory_teams=len(teams),retry_attempted=len(fresh),replaced_teams=len(replacements),validated=n,stats_gained=n-275,roster_pages=sum(r['roster_status']=='parsed' for r in audit),reported_players=len(p),roster_only=len(result[FILES[1]])-len(p),split_players_gp_gs_unverified=sum(r.get('gp_gs_status')=='split_rows_unverified' for r in p))
    for field in ('height_in','position','class','weight_lb'):s[field+'_count']=sum(bool(r.get(field)) for r in p)
    assert n>=275 and len(p)>=3988
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n')
    print(json.dumps(s,indent=2))
    print('\nRemaining statistics exceptions:')
    for r in audit:
        if r['stats_status']!='validated':
            latest=fresh.get(r['team_id'],{})
            print(r['team'],latest.get('stats_error') or r.get('stats_error',''))
    print('\nTargeted retry outcomes:')
    for tid,r in fresh.items():
        print(r['team'],r['stats_status'],r['roster_status'],'merged' if tid in replacements else 'baseline kept',r.get('stats_error',''))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('prepare','merge'));ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--retry',type=Path);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.mode=='prepare':prepare(a.baseline,a.out)
    else:merge(a.baseline,a.retry,a.out)
