#!/usr/bin/env python3
"""Run existing pinned daily models using matched main recovery evidence.
Legacy operation unchanged before first recovery release.
"""
import argparse,sys,os,json,subprocess,tempfile,shutil
from pathlib import Path
import pbp_daily_integration as overlay
import pbp_recovery_stage as stage
from pbp_main_publish import META,INDEX,SIDE,PUBLIC
def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*map(str,args)],text=True).strip()
def has(repo,rev,path):
    return subprocess.run(["git","-C",str(repo),"cat-file","-e",rev+":"+str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
def run(mode,models,args):
    # grade args repo syn espn synpin rosterpin feed; possession also prior/out/bootstrap.
    repo,syn,espn,sp,rp=map(str,args[:5]);repo=Path(repo).resolve();syn=Path(syn).resolve()
    models=Path(models).resolve()
    sys.path.insert(0,str(models))
    from daily_publish import select
    sp=git(syn,"rev-parse","--verify",sp+"^{commit}")
    rev,day=select(repo,syn,espn,sp)
    script="daily_publish.py" if mode=="grades" else "possession_daily.py"
    v3=os.environ.get("PBP_RECOVERY_V3","off")
    if v3 not in ("off","shadow"):raise ValueError("Unknown V3 activation mode")
    if v3=="shadow" and os.environ.get("OPPORTUNITY_MODE")!="verify":raise ValueError("V3 shadow requires verify mode; live activation is not approved")
    if not has(repo,rev,META):
        # Do not fall back to strict after recovery activation. If a newer
        # selected snapshot has no recovery metadata, hold instead.
        if v3=="shadow" or os.environ.get("PBP_RECOVERY_REQUIRED")=="1" or has(repo,git(repo,"rev-parse",espn),META):raise ValueError("Matched recovery snapshot unavailable; retaining published grades")
        subprocess.run([sys.executable,script,*args],cwd=models,check=True);return
    with tempfile.TemporaryDirectory(prefix="pbp-model-") as tmp:
        w=Path(tmp);src=w/"source";src.mkdir()
        paths=["public/portal_game_logs_2027",*map(str,PUBLIC),"data/advanced_2027_pbp","data/advanced_2027_verified_games","data/advanced_2027_player_box.csv.gz","data/roster_2027_advanced.json",str(META),str(INDEX),str(SIDE)]
        with subprocess.Popen(["git","-C",str(repo),"archive",rev,*paths],stdout=subprocess.PIPE) as p:
            subprocess.run(["tar","-x","-C",str(src)],stdin=p.stdout,check=True)
            if p.wait():raise ValueError("Missing recovery archive")
        meta=stage.read(src/META)
        if meta["through"]!=day:raise ValueError("Recovery and Synergy cutoff mismatch")
        shutil.copyfile(src/META,src/"summary.json")
        roster=w/"roster.json"
        roster.write_bytes(subprocess.check_output(["git","-C",str(repo),"show",rp+":research_data/staged/roster_2027_fast_ready.json"]))
        if stage.sha(roster)!=meta["rosterSha256"]:raise ValueError("Recovery roster pin mismatch")
        env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parent),PBP_RECOVERY_STAGE=str(src),PBP_RECOVERY_SOURCE=str(src),PBP_RECOVERY_ESPN=rev,PBP_RECOVERY_ROSTER=str(roster))
        work=w/"models";overlay.copy_models(models,work)
        if mode=="grades":overlay.prep_grade(work)
        else:overlay.prep_possession(work)
        if v3=="shadow":
            from pbp_v3_overlay import prepare
            prepare(work,mode)
        subprocess.run([sys.executable,script,*args],cwd=work,env=env,check=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["grades","possession"]);p.add_argument("models");p.add_argument("args",nargs=argparse.REMAINDER)
    a=p.parse_args();run(a.mode,a.models,a.args)
