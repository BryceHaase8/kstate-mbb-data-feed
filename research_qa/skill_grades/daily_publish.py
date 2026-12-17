"""Select aligned archives, score in fresh scratch space and write only grades.json."""
from datetime import datetime,timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import json,os,re,subprocess,sys,tempfile
from daily_inputs import overlay
from replay_gate import merge
from bayes_review import SKILLS

OLD='f83b6961d06270bcdd20068c131fa5a612df60ce'
ROSTER='research_data/staged/roster_2027_fast_ready.json'
LOG='public/portal_game_logs_2027/manifest.json'


def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()


def read(repo,rev,file):
    return json.loads(git(repo,'show',rev+':'+file))


def select(repo,syn,espn,synpin):
    # Morning pregame export convention. Never consume ESPN games beyond its cutoff.
    stamp=datetime.fromisoformat(git(syn,'show','-s','--format=%cI',synpin)).astimezone(ZoneInfo('America/Chicago'))
    if 'refresh synergy pregame exports' not in git(syn,'show','-s','--format=%s',synpin).lower():
        raise ValueError('Unrecognized Synergy export')
    through=(stamp.date()-timedelta(days=1)).isoformat()
    for rev in git(repo,'rev-list','--first-parent','-80',espn).splitlines():
        log=read(repo,rev,LOG)
        if log["latestGameDate"]>through: continue
        if log["latestGameDate"]<through: raise ValueError("Waiting for matching ESPN cutoff")
        if log['season']!=2027: raise ValueError('Unexpected season')
        return rev,log['latestGameDate']
    raise ValueError('No matched export in available history')


def verify(root,day):
    games={}
    for f in (root/'public/portal_game_logs_2027').glob('games_*.json'):
        for rows in json.loads(f.read_text())['players'].values():
            for row in rows: games[str(row[1])]=row[2]
    if max(games.values())!=day: raise ValueError('Box date mismatch')
    shots=set()
    for f in (root/'public/portal_shots_2027').glob('shots_*.json'):
        for rows in json.loads(f.read_text())['players'].values():
            shots.update(str(r[0]) for r in rows)
    lineups={p.stem for p in (root/'data/advanced_2027_verified_games').glob('*.json')}
    for ids in [shots,lineups]:
        if not any(games.get(i)==day for i in ids):raise ValueError('Waiting on advanced game coverage')


def assemble(d,roster,day,previous):
    keys=[str(i)+':'+str(t) for i,_,t,*_ in roster['players']]
    if roster['rosterSeason']!=2027 or len(keys)<5500 or len(keys)<previous['count']*.99:
        raise ValueError('Roster coverage loss')
    if any(not re.fullmatch('[0-9]+:[0-9]+',k) for k in keys):raise ValueError('Invalid identity')
    cols=[json.loads((d/f'grade{i}.json').read_text())[1] for i in range(1,17)]
    defense=json.loads((d/'defense.json').read_text())
    if any(len(v)!=4 for v in defense.values()):raise ValueError('Defense shape')
    cols.extend({k:r[i] for k,r in defense.items()} for i in range(4))
    values=merge(keys,cols)
    if day<previous['through']:raise ValueError('Refusing rollback')
    for k in SKILLS:
        if len({p[k] for p in values.values()})<10:raise ValueError('Collapsed distribution')
    return dict(season=2027,through=day,count=len(keys),grades=values)


def run(repo,syn,espn,synpin,rosterpin,feed):
    prev=json.loads(feed.read_text())
    rev,day=select(repo,syn,espn,synpin)
    print('Selected',day,rev,synpin,flush=True)
    research=os.environ.get('OPPORTUNITY_RESEARCH')=='1'
    mode=os.environ.get('OPPORTUNITY_MODE','off')
    if mode not in ('off','publish','verify') or (research and mode!='off'):
        raise ValueError('Invalid opportunity mode')
    enabled=research or mode!='off'
    if day<prev['through'] or (day==prev['through'] and not research and mode!='verify'):
        print('No newer aligned batch')
        return
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        old,new=d/'old',d/'new'
        for root,pin in [(old,OLD),(new,rev)]:
            root.mkdir()
            with subprocess.Popen(['git','-C',repo,'archive',pin,'public/portal_game_logs_2027','public/portal_shots_2027','data/advanced_2027_pbp','data/advanced_2027_verified_games','data/advanced_2027_player_box.csv.gz','data/roster_2027_advanced.json'],stdout=subprocess.PIPE) as p:
                subprocess.run(['tar','-x','-C',root],stdin=p.stdout,check=True)
                if p.wait():raise ValueError('Archive unavailable')
            (root/'scripts').mkdir()
            (root/'scripts/publish_2027_advanced.py').write_text(git(repo,'show',OLD+':scripts/publish_2027_advanced.py')+'\n')
        if enabled:
            (new/'data/current_player_season_stats.csv').write_text(git(repo,'show',rev+':data/current_player_season_stats.csv')+'\n')
        verify(new,day)
        roster=read(repo,rosterpin,ROSTER)
        file=new/'data/roster_2027_advanced.json'
        file.write_text(json.dumps(roster))
        tree=overlay(repo,rev,file)
        env=dict(os.environ,REPLAY_PRIVATE_DIR=str(d),OPENBLAS_NUM_THREADS='1',GRADE_ESPN=tree,GRADE_SYN=synpin,GRADE_DATE=day)
        if enabled: env["OPPORTUNITY_RESEARCH"]="1"
        node=['node','--max-old-space-size=4800']
        def call(args,out=None):
            subprocess.run(args,env=env,check=True,stdout=out)
        with (d/'inputs.json').open('w') as out:
            call(node+['bayes_inputs.cjs',repo,syn],out)
        folder=d/'refresh'
        call(node+['replay_extract.cjs',repo,syn,folder])
        for group in ['shots','actions','roles']:
            call(node+['replay_score.cjs',d,group])
        call([sys.executable,'daily_defense.py',old,new,day,folder/'defense.json'])
        result=assemble(folder,roster,day,prev)
        if enabled:
            from opportunity_preview import preview
            if research and day==prev['through'] and result!=prev:
                raise ValueError('V1 replay differs from published snapshot')
            with (d/'sy.json').open('w') as out:
                call(node+['opportunity_counts.cjs',folder,day],out)
            with (d/'opps.json').open('w') as out:
                call([sys.executable,'opportunity_events.py',new],out)
            candidate,full=preview(d,result)
            if research:
                return candidate,full
            if mode=='verify' and day==prev['through']:
                if candidate!=prev and result!=prev:
                    raise ValueError('Unexpected same-date result')
                print('Verified same-day replay', 'V2' if candidate==prev else 'V1')
            result=candidate
        stage=feed.with_suffix('.tmp')
        stage.write_text(json.dumps(result,separators=(',',':')))
        stage.replace(feed)


if __name__=='__main__':
    repo,syn,espn,sp,rp,feed=sys.argv[1:]
    run(Path(repo).resolve(),Path(syn).resolve(),espn,sp,rp,Path(feed))
