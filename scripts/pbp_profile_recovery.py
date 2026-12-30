#!/usr/bin/env python3
"""Add newly verified recovered shots to Profiles' private extraction only.
Original public source commit remains the stability provenance.
"""
import argparse,subprocess,sys,tempfile,os
from pathlib import Path
import pbp_daily_integration as overlay
def run(models,args):
    models=Path(models).resolve()
    with tempfile.TemporaryDirectory(prefix="pbp-profile-") as tmp:
        work=Path(tmp)/"models";overlay.copy_models(models,work)
        f=work/"profile_events.py"
        old="    (d/'events.json').write_text(json.dumps(actions(d/'data')))"
        new="""    from pbp_profile_recovery import append_shots
    append_shots(repo,rev,d)
    (d/'events.json').write_text(json.dumps(actions(d/'data')))"""
        overlay.replace(f,old,new)
        env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parent))
        subprocess.run([sys.executable,"profile_publish.py",*args],cwd=work,env=env,check=True)
def append_shots(repo,rev,d):
    import pbp_recovery_stage as s
    from pbp_recovery_reader import read_game
    from pbp_main_publish import META,SIDE
    exists=subprocess.run(["git","-C",str(repo),"cat-file","-e",rev+":"+str(META)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    if not exists:return
    with subprocess.Popen(["git","-C",str(repo),"archive",rev,str(META),str(SIDE)],stdout=subprocess.PIPE) as p:
        subprocess.run(["tar","-x","-C",str(d)],stdin=p.stdout,check=True)
        if p.wait():raise ValueError("Missing recovery evidence")
    meta=s.read(d/META);n=0
    for f in sorted((d/SIDE).glob("*.json.gz")):
        r=read_game(f)
        if r["shots"] is None:continue
        out=d/"data/advanced_2027_verified_games"/(r["gameId"]+".json")
        if out.exists():
            old=s.read(out)
            if old.get("shots") is not None or old.get("lineup") is not None:raise ValueError("Recovered shot duplicates strict cache")
        s.pub.save_json(out,s.cache(r["gameId"],r["shots"],None));n+=1
    if n!=meta["added"].get("shots",0):raise ValueError("Recovered shot count mismatch")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("models");p.add_argument("args",nargs=argparse.REMAINDER)
    a=p.parse_args();run(a.models,a.args)
