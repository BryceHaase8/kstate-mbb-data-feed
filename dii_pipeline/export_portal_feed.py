"""Versioned static JSON contract for eventual Portal Site integration.

No publishing to the DI feed, Netlify, or staff sheets. Candidate only.
"""
import argparse,json,csv,hashlib
from pathlib import Path
from datetime import datetime,timezone
from scrape_d2 import STATS

SCHEMA='d2-feed-v1'
TEXT=['name','jersey','position','class','hometown','previous_school','high_school','bio_url','headshot_url','stats_url','roster_url','fetched_at','source_provider','gp_gs_status','roster_match']
INT=STATS+['height_in','weight_lb','fg2m','fg2a','source_row_count','source_gp_sum','source_gs_sum']
FLOAT=['fg_pct','fg2_pct','fg3_pct','ft_pct','efg_pct','ts_pct_est']+[k+'_pg' for k in ['pts','reb','ast','stl','blk','tov','oreb','dreb','minutes']]+[k+'_per40' for k in ['pts','reb','ast','stl','blk','tov','oreb','dreb']]
def read(p):
    with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def numeric(v,fn):
    return None if v is None or v=='' else fn(v)
def dump(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n',encoding='utf-8')
def build(source,out,season='2026-27'):
    summary=json.loads((source/'summary.json').read_text())
    teams=read(source/'d2_teams.csv')
    audit=read(source/'d2_data_quality.csv')
    raw=read(source/'d2_player_season_stats.csv')
    assert len({t['team_id'] for t in teams})==len(teams)==summary['directory_teams']
    assert len({a['team_id'] for a in audit})==len(audit)==len(teams)
    by={a['team_id']:a for a in audit}
    assert set(by)=={t['team_id'] for t in teams}
    assert len({p['player_key'] for p in raw})==len(raw)
    records=[]
    for p in raw:
        tid=p['team_id'];assert tid in by and p['season']==season
        status=p['stats_status'];assert status in ('reported','not_reported')
        if status=='reported':assert by[tid]['stats_status']=='validated'
        row={'player_season_id':f"d2:{season}:{p['player_key']}",'source_player_key':p['player_key'],'division':2,'season':season,'team_id':'d2:'+tid,'stats_status':status,'team':p['team'],'conference':p['conference']}
        for k in TEXT:row[k]=p.get(k) or None
        for k in INT:row[k]=numeric(p.get(k),int)
        for k in FLOAT:row[k]=numeric(p.get(k),float)
        if row['gp_gs_status']=='split_rows_unverified':
            assert row['gp'] is None and row['gs'] is None
        if status=='not_reported':assert all(row[k] is None for k in STATS)
        records.append(row)
    assert sum(p['stats_status']=='reported' for p in records)==summary['reported_players']
    assert sum(p['stats_status']=='not_reported' for p in records)==summary['roster_only']
    assert sum(a['stats_status']=='validated' for a in audit)==summary['validated']
    team_rows=[]
    for t in teams:
        a=by[t['team_id']]
        team_rows.append({'team_id':'d2:'+t['team_id'],'ncaa_org_id':t['team_id'],'division':2,'season':season,'name':t['team'],'conference':t['conference'],'state':t.get('state') or None,'athletics_url':t.get('athletics_url') or None,'stats_status':a['stats_status'],'roster_status':a['roster_status'],'stats_url':a.get('stats_url') or None,'roster_url':a.get('roster_url') or None})
    out.mkdir(parents=True,exist_ok=True)
    dump(out/'players.json',records);dump(out/'teams.json',team_rows)
    manifest={'schema_version':SCHEMA,'season':season,'division':2,'generated_at':datetime.now(timezone.utc).isoformat(),'status':'candidate_not_published','coverage':summary,'identity_note':'Season-scoped keys; cross-season and DI transfer identity resolution not implemented.','freshness_note':'Each record retains its original fetched_at; candidate build time is not a fresh scrape.','files':{}}
    for name in ('players.json','teams.json'):
        b=(out/name).read_bytes();manifest['files'][name]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
    dump(out/'manifest.json',manifest)
    print(f'{SCHEMA}: {len(records)} player-season records, {len(team_rows)} team records; candidate only.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.source,a.out)
