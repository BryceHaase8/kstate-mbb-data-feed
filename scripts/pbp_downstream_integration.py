#!/usr/bin/env python3
"""Actual matched Profiles / System Fit / Roster Value shadow integration.
Only aggregates leave scratch; no commits or published feed changes.
"""
import argparse, json, os, subprocess, sys, tempfile, shutil
from collections import Counter
from pathlib import Path
import pbp_daily_integration as daily
import pbp_recovery_stage as stage
from pbp_recovery_reader import read_game

PROFILE_ESPN="2419a33ae1259308db0bc70171a3fd7d8b584bea"
PREV_FEED="cbf2e6724ce1594138060d2d4f0deaa2a7dab8c1"
PREV_ESPN="4cede183fcd986686ff19fa7d4cf2b65594e8a81"
PREV_SYN="6838db92a11f82f9d5fafc5507cb6475868199fa"
FIT_SYN="d8b9c66ecb38e00b9520b53f3f2a319d6fc7f53f"
VALUE_ESPN="eb5e381dc7853079cc5c3084e3dfea774dd42697"
FEED="d4cd53a0feaf138e182c1cb8d0ee06e28bc86cf1"
ROSTER="d3283b1c0a31900b6422fd249183eb47b5904c66"
PREV_ROSTER=ROSTER

def git(repo,*args,env=None):
    return subprocess.check_output(["git","-C",str(repo),*map(str,args)],env=env).decode().strip()
def read(path):return stage.read(Path(path))
def write(path,obj):stage.pub.save_json(Path(path),obj)
def archive(repo,rev,root,*paths):
    root.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(["git","-C",str(repo),"archive",rev,*paths],stdout=subprocess.PIPE) as p:
        subprocess.run(["tar","-x","-C",str(root)],stdin=p.stdout,check=True)
        if p.wait():raise ValueError("Missing snapshot archive")
def call(cwd,*args,env=None):
    subprocess.run(list(map(str,args)),cwd=cwd,env=env,check=True)
def local_commit(repo,base,stage_root,root):
    # Profile's real entry point accepts a commit not a tree. This commit
    # exists in the runner's private clone only, with no updated ref or push.
    # Add only new shot caches. No provisional lineup stats enter this tree.
    extras=root/"shot-cache";extras.mkdir()
    for f in sorted((stage_root/"data/advanced_2027_recovery_v2").glob("*.json.gz")):
        r=read_game(f)
        if r["shots"] is None:continue
        write(extras/(r["gameId"]+".json"),stage.cache(r["gameId"],r["shots"],None))
    summaryfile=stage_root/"summary.json"
    if not summaryfile.exists():summaryfile=stage_root/"recovery/summary.json"
    assert len(list(extras.glob("*.json")))==read(summaryfile)["added"].get("shots",0)
    with tempfile.TemporaryDirectory() as d:
        env=dict(os.environ,GIT_INDEX_FILE=d+"/idx",GIT_AUTHOR_NAME="Local shadow",GIT_AUTHOR_EMAIL="shadow@invalid",GIT_COMMITTER_NAME="Local shadow",GIT_COMMITTER_EMAIL="shadow@invalid")
        git(repo,"read-tree",base,env=env)
        files=[]
        for k in ("shots","onoff","positions"):
            folder=stage_root/"public"/f"portal_{k}_2027"
            files.extend((f,"public/"+folder.name+"/"+f.name) for f in sorted(folder.glob("*.json")))
        files.extend((f,"data/advanced_2027_verified_games/"+f.name) for f in sorted(extras.glob("*.json")))
        for f,path in files:
            oid=git(repo,"hash-object","-w",str(f),env=env)
            git(repo,"update-index","--add","--cacheinfo","100644,"+oid+","+path,env=env)
        t=git(repo,"write-tree",env=env)
        return git(repo,"commit-tree",t,"-p",base,"-m","Private PBP recovery shadow",env=env)

def profile_compare(a,b):
    assert set(a)==set(b)=={"version","season","through","count","players"}
    assert {k:v for k,v in a.items() if k!="players"}=={k:v for k,v in b.items() if k!="players"}
    p,q=a["players"],b["players"];assert p.keys()==q.keys()
    fields=("position","archetype","traits")
    out={"playersChanged":sum(p[k]!=q[k] for k in p),"count":len(p)}
    for f in fields:
        out[f+"Changed"]=sum(p[k][f]!=q[k][f] for k in p)
        out[f+"Lost"]=sum(bool(p[k][f]) and not q[k][f] for k in p)
        out[f+"Gained"]=sum(not p[k][f] and bool(q[k][f]) for k in p)
    out["kstateChanged"]=sum(p[k]!=q[k] for k in p if k.endswith(":2306"))
    return out
def fit_compare(a,b):
    assert {k:v for k,v in a.items() if k!="players"}=={k:v for k,v in b.items() if k!="players"}
    p,q=a["players"],b["players"];assert p.keys()==q.keys()
    d=daily.stats([v[0] for v in p.values()],[q[k][0] for k in p])
    d["efficiencyChanged"]=sum(p[k][1]!=q[k][1] for k in p)
    d["kstateMaxAbs"]=max(abs(p[k][0]-q[k][0]) for k in p if k.endswith(":2306"))
    return d
def value_compare(a,b):
    for k in ("schema","season","through","asOf","profilesThrough","fitThrough","reserve","target"):assert a[k]==b[k]
    p,q=a["players"],b["players"]
    common=p.keys()&q.keys()
    assert all(p[k]["prices"]==q[k]["prices"] and p[k]["mpg"]==q[k]["mpg"] and p[k]["impact"]==q[k]["impact"] for k in common),"Recovery unexpectedly changed factual or price inputs"
    return dict(basePlayers=len(p),candidatePlayers=len(q),added=len(q.keys()-p.keys()),lost=len(p.keys()-q.keys()),slotChanges=sum(p[k]["slot"]!=q[k]["slot"] for k in common),baseCost=a["levels"]["base"]["cost"],candidateCost=b["levels"]["base"]["cost"],levelCostsChanged=sum(a["levels"][k]["cost"]!=b["levels"][k]["cost"] for k in a["levels"]))

def downstream(a,w,src,st,grades,poss,result):
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1")
    root=w/"downstream";root.mkdir()
    def save():
        write(a.out/"summary.json",result)
        print("DOWNSTREAM_PROGRESS="+json.dumps({k:v for k,v in result.items() if k not in ("stage","gradeChanges")},sort_keys=True),flush=True)
    # Reconstruct the previous-day stability state exactly as profile_publish.calculate.
    prior=root/"prior";archive(a.repo,PREV_FEED,prior,"grades.json","possession.json","profiles.json")
    profile=a.profile.resolve()
    call(profile,sys.executable,"profile_stability_test.py",env=env)
    call(profile,sys.executable,"profile_v4_test.py",env=env)
    call(profile,sys.executable,"profile_v4.py",a.repo,a.syn,PREV_ESPN,PREV_SYN,PREV_ROSTER,prior/"grades.json",prior/"possession.json",prior/"raw",env=env)
    prev=prior/"state"
    code="import json,sys;from pathlib import Path;from profile_publish import restore; p=Path(sys.argv[1]); (p/'state').write_text(json.dumps(restore(json.loads((p/'raw.private').read_text()),json.loads((p/'profiles.json').read_text()))))"
    call(profile,sys.executable,"-c",code,prior,env=env)
    candidate_prev=prev
    if getattr(a,"prev_release",None):
        previous=a.prev_release
        prevdoc=read(previous/"release.json")
        prior_candidate=root/"prior-candidate";prior_candidate.mkdir()
        prevrev=local_commit(a.repo,prevdoc["pins"]["profileEspn"],previous,prior_candidate)
        for f in ("grades.json","possession.json","profiles.json"):shutil.copyfile(previous/f,prior_candidate/f)
        call(profile,sys.executable,"profile_v4.py",a.repo,a.syn,prevrev,prevdoc["pins"]["gradeSynergy"],prevdoc["pins"]["roster"],prior_candidate/"grades.json",prior_candidate/"possession.json",prior_candidate/"raw",env=env)
        call(profile,sys.executable,"-c",code,prior_candidate,env=env)
        candidate_prev=prior_candidate/"state"
    control=root/"control";candidate=root/"candidate"
    for d in (control,candidate):d.mkdir()
    for f in ("grades.json","possession.json"):shutil.copyfile(a.published/f,control/f)
    shutil.copyfile(grades,candidate/"grades.json");shutil.copyfile(poss,candidate/"possession.json")
    rev=local_commit(a.repo,PROFILE_ESPN,st,root)
    for d,pin in ((control,PROFILE_ESPN),(candidate,rev)):
        call(profile,sys.executable,"profile_v4.py",a.repo,a.syn,pin,a.synpin,ROSTER,d/"grades.json",d/"possession.json",d/"profiles.json",prev if d==control else candidate_prev,env=env)
        code="import json,sys;from pathlib import Path;from profile_publish import check;p=Path(sys.argv[1]);check(json.loads((p/'profiles.json').read_text()),json.loads((p/'grades.json').read_text()))"
        call(profile,sys.executable,"-c",code,d,env=env)
    old,new=read(control/"profiles.json"),read(candidate/"profiles.json")
    prod=read(a.published/"profiles.json")
    result["profiles"]={"controlVsPublished":profile_compare(prod,old),"candidateVsControl":profile_compare(old,new)}
    save()
    assert old==prod,"Profile control mismatch"
    # System Fit's production source uses main roster and the older UTC-day
    # Synergy snapshot. Keep both pinned exactly as actually used in its run.
    fitroot=root/"fit-inputs"
    archive(a.repo,PROFILE_ESPN,fitroot,"data/roster_2027_advanced.json","public/portal_game_logs_2027","public/portal_factual_data.json")
    fit=a.fit.resolve(); fit_env=dict(env,RESEARCH=str(a.fit_research.resolve()))
    for d in (control,candidate):
        call(fit,"bash","run.sh",d,fitroot,a.syn,FIT_SYN,d/"system-fit.json",env=fit_env)
        call(fit,"node","verify.cjs",d,env=fit_env)
        # Actual publication guard in a scratch sibling 'incoming' directory.
        incoming=root/"incoming";incoming.mkdir(exist_ok=True)
        shutil.copyfile(d/"system-fit.json",incoming/"system-fit.json")
        call(d,"node",fit/"guard.cjs",env=fit_env)
    old,new=read(control/"system-fit.json"),read(candidate/"system-fit.json")
    prod=read(a.published/"system-fit.json")
    result["fit"]={"controlVsPublished":fit_compare(prod,old),"candidateVsControl":fit_compare(old,new)}
    save()
    assert old==prod,"System Fit control mismatch"
    # Roster Value actual build/verification/guard on identical Stock/Impact/
    # roster inputs. Only Profiles and Fit are changed in candidate.
    vsrc=root/"value-inputs"
    archive(a.repo,FEED,vsrc,"stock-v6.json","roster-2028.json","impact.json")
    archive(a.repo,VALUE_ESPN,vsrc,"data/roster_2027_advanced.json","public/portal_game_logs_2027")
    strategy=a.strategy.resolve()
    for d in (control,candidate):
        for f in ("profiles.json","system-fit.json"):shutil.copyfile(d/f,vsrc/f)
        pins=d/"source-pins.json";dest=d/"value-2028.json"
        call(strategy,"node","input_guard.cjs","prepare",vsrc,pins,env=env)
        call(strategy,"node","build.cjs",vsrc,dest,env=env)
        call(strategy,"node","verify.cjs",dest,env=env)
        call(strategy,"node","input_guard.cjs","publish",vsrc,pins,dest,a.published/"strategy/value-2028.json",env=env)
    old,new=read(control/"value-2028.json"),read(candidate/"value-2028.json")
    prod=read(a.published/"strategy/value-2028.json")
    result["rosterValue"]={"controlVsPublished":value_compare(prod,old),"candidateVsControl":value_compare(old,new),"controlExact":old==prod}
    save()
    assert old==prod,"Roster Value control mismatch"
    print("PBP_DOWNSTREAM_SUMMARY="+json.dumps(result,sort_keys=True),flush=True)
    if getattr(a,"release_callback",None):
        a.release_callback(a,root,src,st,candidate,result)
    if os.environ.get("PBP_TEST_RELEASE")=="1":
        import pbp_release_audit
        pbp_release_audit.run(a,root,src,st,candidate,result)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","syn","defense","battle","published","history","out","profile","fit","fit-research","strategy"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("espn","synpin","roster","day"):p.add_argument("--"+k,required=True)
    p.add_argument("--expected",action="store_true")
    args=p.parse_args()
    for k in ("profile","fit","fit_research","strategy"):setattr(args,k,getattr(args,k).resolve())
    daily.run(args,downstream)
