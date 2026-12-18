"""Rebuild into a new private scratch folder using the existing matched-date loader."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from daily_publish import git,read,select,verify,OLD,ROSTER
from battle_data import load
from possession_model import Model,boards,historical
from possession_release import release,anchor
import pickle

def run(repo,syn,espn,synergy,rosterpin,priorfile,out,reference=False):
    sp=git(syn,'rev-parse','--verify',synergy+'^{commit}')
    rev,day=select(repo,syn,espn,sp)
    roster=read(repo,rosterpin,ROSTER)
    if roster['rosterSeason']!=2027 or len(roster['players'])<5500:raise ValueError('Unexpected roster')
    if out.exists():raise FileExistsError(out)
    if not reference and not (out.parent/'possession_scale.json').is_file():raise ValueError('Missing frozen scale')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        with subprocess.Popen(['git','-C',repo,'archive',rev,'public/portal_game_logs_2027','public/portal_shots_2027',
          'data/advanced_2027_pbp','data/advanced_2027_verified_games','data/current_player_season_stats.csv',
          'data/advanced_2027_player_box.csv.gz'],stdout=subprocess.PIPE) as p:
            subprocess.run(['tar','-x','-C',root],stdin=p.stdout,check=True)
            if p.wait():raise ValueError('Archive unavailable')
        (root/'scripts').mkdir()
        (root/'scripts/publish_2027_advanced.py').write_text(git(repo,'show',OLD+':scripts/publish_2027_advanced.py')+'\n')
        rosterfile=root/'data/roster_2027_advanced.json'
        rosterfile.write_text(json.dumps(roster))
        verify(root,day)
        stamp=day.replace('-','')
        ctx=json.loads(subprocess.check_output(['node',Path(__file__).with_name('possession_context.cjs'),syn,rosterfile,("20261207=cd146cfaa274c3e3bba2c4c3067eae1fa1b21dff" if reference else stamp+"="+sp)]))
        if len(ctx["20261207" if reference else stamp])<.75*len(roster['players']):raise ValueError('Sparse Synergy links')
        keys,logs,games=load(root)
        history=historical(root/'data/current_player_season_stats.csv',keys)
        with priorfile.open('rb') as f:prior=pickle.load(f)
        b=Model(keys,logs,games,history,boards(root,keys,games),prior,ctx)
        if reference:
            with (out.parent/'possession_scale.json').open('x') as f:
                json.dump(dict(reference=20261207,scale=anchor(b)),f)
            return
        release(b,root,out)
        (out/'sources.json').write_text(json.dumps(dict(day=day,espn=rev,synergy=sp,roster=git(repo,'rev-parse',rosterpin))))

if __name__=='__main__':
    os.umask(0o077)
    repo,syn,espn,sp,rp,prior,out=sys.argv[1:8]
    if sys.argv[8:]==['--bootstrap']:
        run(Path(repo).resolve(),Path(syn).resolve(),'f6715863ac130e92c0679a839c0bfb9fca03058e',
            '9e69bc5f3f98602a8ddfb07a7a4b8234ce0cb730','6a37b6f42d9c18b2ab7c15f2348ae5b480b355c7',
            Path(prior),Path(out),reference=True)
    run(Path(repo).resolve(),Path(syn).resolve(),espn,sp,rp,Path(prior),Path(out))
