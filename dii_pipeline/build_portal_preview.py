"""DI-shaped development adapter. No fabricated ESPN IDs; partial stats separate."""
import argparse,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
from scrape_d2 import norm,ratio
from export_portal_feed import build,dump,read

MAP={'mpg':'minutes_pg','ppg':'pts_pg','rpg':'reb_pg','apg':'ast_pg','spg':'stl_pg','bpg':'blk_pg','topg':'tov_pg','two_pm':'fg2m','two_pa':'fg2a','two_pt_pct':'fg2_pct','three_pm':'fg3m','three_pa':'fg3a','three_pt_pct':'fg3_pct','ts_pct':'ts_pct_est'}
DIRECT='gp gs minutes pts reb ast stl blk tov pf fgm fga fg_pct ftm fta ft_pct oreb dreb efg_pct'.split()
def div(a,b):
    return ratio(a,b) if a is not None and b else None
def record(p,year):
    r={k:p.get(k) for k in DIRECT}
    r.update({k:p.get(v) for k,v in MAP.items()})
    r.update(season=year,seasonLabel=p['season'],name=p['name'],teamId=p['team_id'],team=p['team'],position=p.get('position'),jersey=p.get('jersey'),headshot=p.get('headshot_url'),division=2,statsStatus=p['stats_status'],heightIn=p.get('height_in'),weightLb=p.get('weight_lb'),classYear=p.get('class'),sourcePlayerKey=p['source_player_key'],sourceURL=p.get('stats_url'),fetchedAt=p.get('fetched_at'),tsPctEstimated=True)
    r.update(ast_to=div(r['ast'],r['tov']),two_pa_pg=div(r['two_pa'],r['gp']),three_pa_pg=div(r['three_pa'],r['gp']),fta_pg=div(r['fta'],r['gp']),two_attempt_share=div(r['two_pa'],r['fga']),three_attempt_share=div(r['three_pa'],r['fga']))
    return r

def partial_rows(paths,teams):
    known={t['team_id'].split(':',1)[1]:t for t in teams}
    selected={}
    for path in paths:
        if not path.exists():continue
        rows=read(path)
        per={}
        for p in rows:
            tid=p['team_id']
            if tid not in known or known[tid]['stats_status']=='validated':continue
            per.setdefault(tid,[]).append(p)
        for tid,ps in per.items():
            if len({norm(p['name']) for p in ps})!=len(ps):raise ValueError('duplicate partial player identity')
            if tid in selected and len(ps)<len(selected[tid]):continue
            selected[tid]=ps
    out=[]
    for tid,ps in selected.items():
        for p in ps:
            d={'teamId':'d2:'+tid,'team':known[tid]['name'],'name':p['name'],'division':2,'season':2027,'seasonLabel':'2026-27','statsStatus':'partial_unreconciled','sourceURL':p['source_url'],'fetchedAt':p.get('fetched_at') or None,'identityStatus':'unlinked'}
            for k in ('gp','minutes','pts','fgm','fga','fg3m','fg3a','ftm','fta','oreb','dreb','reb','ast','stl','blk'):d[k]=int(p[k])
            d.update(gs=None,pf=None,tov=None,ppg=div(d['pts'],d['gp']),rpg=div(d['reb'],d['gp']),apg=div(d['ast'],d['gp']),mpg=div(d['minutes'],d['gp']),three_pm=d['fg3m'],three_pa=d['fg3a'],three_pt_pct=div(d['fg3m'],d['fg3a']),fg_pct=div(d['fgm'],d['fga']),ft_pct=div(d['ftm'],d['fta']),efg_pct=div(d['fgm']+.5*d['fg3m'],d['fga']))
            out.append(d)
    return out

def run(source,out,partial):
    build(source,out)
    rows=json.loads((out/'players.json').read_text())
    teams=json.loads((out/'teams.json').read_text())
    players={}
    for p in rows:
        # Season-specific keys cannot be used as cross-season/staff identity yet.
        key=p['player_season_id'];r=record(p,2027)
        assert key.startswith('d2:') and key not in players
        players[key]={'playerId':key,'espnAthleteId':None,'division':2,'identityStatus':'season_scoped','latest':r,'seasons':[r]}
    provisional=partial_rows(partial,teams)
    payload={'schemaVersion':'d2-portal-preview-v1','generatedAt':datetime.now(timezone.utc).isoformat(),'latestSeason':2027,'seasonLabel':'2026-27','seasonCount':1,'seasons':[2027],'playerSeasonCount':len(players),'playerCount':len(players),'scope':'DII factual data only; not production-compatible until UI adapter is implemented','players':players,'partialPlayers':provisional,'partialSchoolCount':len({r['teamId'] for r in provisional})}
    dump(out/'portal_d2_preview.json',payload)
    manifest=json.loads((out/'manifest.json').read_text())
    b=(out/'portal_d2_preview.json').read_bytes()
    manifest['files']['portal_d2_preview.json']={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
    manifest['partial_player_count']=len(provisional);manifest['partial_school_count']=payload['partialSchoolCount']
    dump(out/'manifest.json',manifest)
    print('Portal preview:',len(players),'season-scoped player records;',len(provisional),'separate partial records across',payload['partialSchoolCount'],'schools')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--partial',type=Path,action='append',default=[]);a=p.parse_args();run(a.source,a.out,a.partial)
