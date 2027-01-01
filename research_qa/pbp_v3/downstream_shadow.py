"""Combined V3 downstream validation. No private files leave runner scratch."""
import argparse,json,os,subprocess,sys,shutil
from pathlib import Path
import pbp_daily_integration as daily
import pbp_recovery_stage as stage
import pbp_profile_recovery as profile_recovery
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


ESPN="ba5280e01eca592cf8254526bc0b62ad9febe511"
SYN="d44dc5969531e7c8ca668a1256bfe8d9e33686a9"
ROSTER="d3283b1c0a31900b6422fd249183eb47b5904c66"
PREV_FEED="ddc8d408c4c672fb62b911d7ef96f531cb056dd0"
PREV_ESPN="b3766414c07397fc8f582e4430f0568f19685e4b"
PREV_SYN="101937947df52a4157d7246de3a5b7959b544850"
PUBLISHED="3743b1e8de5680f49f8ec7846fdfd4439e032ef9"

def run(a):
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    root=a.out;root.mkdir(exist_ok=False)
    result={"productionWrites":False,"partialLineupIntervalsIncluded":False}
    published=root/"published"
    archive(a.repo,PUBLISHED,published,"grades.json","possession.json","profiles.json","system-fit.json","strategy/value-2028.json","stock-v6.json","roster-2028.json","impact.json")
    assert read(published/"grades.json")==read(a.control_grades)
    assert read(published/"possession.json")==read(a.control_possession)
    g=read(a.grade_report);p=read(a.possession_report)
    assert g["publishedControlExact"] and g["playersChanged"]==1093 and g["unchangedOtherSkills"]==16
    assert p["publishedControlExact"] and p["changed"]["changed"]==502 and p["addedDecisionPlayerGames"]==2446
    result["grades"]=g;result["possession"]=p
    def save():
        write(root/"summary.json",result)
        print("V3_DOWNSTREAM_PROGRESS="+json.dumps({k:v for k,v in result.items() if k not in ("grades","possession")},sort_keys=True),flush=True)
    save()
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",PYTHONPATH=str(a.scripts))
    profile=a.profile
    # Exactly the same private shot append used by the live profile wrapper.
    daily.replace(profile/"profile_events.py","    (d/'events.json').write_text(json.dumps(actions(d/'data')))","    from pbp_profile_recovery import append_shots\n    append_shots(repo,rev,d)\n    (d/'events.json').write_text(json.dumps(actions(d/'data')))")
    call(profile,sys.executable,"profile_stability_test.py",env=env)
    call(profile,sys.executable,"profile_v4_test.py",env=env)
    prior=root/"prior";archive(a.repo,PREV_FEED,prior,"grades.json","possession.json","profiles.json")
    assert read(prior/"profiles.json")["through"]=="2026-12-29"
    call(profile,sys.executable,"profile_v4.py",a.repo,a.syn,PREV_ESPN,PREV_SYN,ROSTER,prior/"grades.json",prior/"possession.json",prior/"raw",env=env)
    code="import json,sys;from pathlib import Path;from profile_publish import restore;p=Path(sys.argv[1]);(p/'state').write_text(json.dumps(restore(json.loads((p/'raw.private').read_text()),json.loads((p/'profiles.json').read_text()))))"
    call(profile,sys.executable,"-c",code,prior,env=env)
    control=root/"control";candidate=root/"candidate"
    for d in (control,candidate):d.mkdir()
    for d,gg,pp in [(control,a.control_grades,a.control_possession),(candidate,a.candidate_grades,a.candidate_possession)]:
        shutil.copyfile(gg,d/"grades.json");shutil.copyfile(pp,d/"possession.json")
        call(profile,sys.executable,"profile_v4.py",a.repo,a.syn,ESPN,SYN,ROSTER,d/"grades.json",d/"possession.json",d/"profiles.json",prior/"state",env=env)
        code="import json,sys;from pathlib import Path;from profile_publish import check;p=Path(sys.argv[1]);check(json.loads((p/'profiles.json').read_text()),json.loads((p/'grades.json').read_text()))"
        call(profile,sys.executable,"-c",code,d,env=env)
    old,new=read(control/"profiles.json"),read(candidate/"profiles.json");prod=read(published/"profiles.json")
    result["profiles"]={"controlVsPublished":profile_compare(prod,old),"candidateVsControl":profile_compare(old,new),"controlExact":old==prod}
    save();assert old==prod,"Profile control mismatch"
    fitroot=root/"fit-inputs"
    archive(a.repo,ESPN,fitroot,"data/roster_2027_advanced.json","public/portal_game_logs_2027","public/portal_factual_data.json")
    fit=a.scripts/"system_fit";fit_env=dict(env,RESEARCH=str(a.fit_research))
    for d in (control,candidate):
        call(fit,"bash","run.sh",d,fitroot,a.syn,PREV_SYN,d/"system-fit.json",env=fit_env)
        call(fit,"node","verify.cjs",d,env=fit_env)
        incoming=root/"incoming";incoming.mkdir(exist_ok=True)
        shutil.copyfile(d/"system-fit.json",incoming/"system-fit.json")
        call(d,"node",fit/"guard.cjs",env=fit_env)
    old,new=read(control/"system-fit.json"),read(candidate/"system-fit.json");prod=read(published/"system-fit.json")
    result["fit"]={"controlVsPublished":fit_compare(prod,old),"candidateVsControl":fit_compare(old,new),"controlExact":old==prod}
    save();assert old==prod,"System Fit control mismatch"
    vsrc=root/"value-inputs"
    archive(a.repo,ESPN,vsrc,"data/roster_2027_advanced.json","public/portal_game_logs_2027")
    for f in ("stock-v6.json","roster-2028.json","impact.json"):shutil.copyfile(published/f,vsrc/f)
    strategy=a.scripts/"roster_strategy"
    for d in (control,candidate):
        for f in ("profiles.json","system-fit.json"):shutil.copyfile(d/f,vsrc/f)
        pins=d/"source-pins.json";dest=d/"value-2028.json"
        call(strategy,"node","input_guard.cjs","prepare",vsrc,pins,env=env)
        call(strategy,"node","build.cjs",vsrc,dest,env=env)
        call(strategy,"node","verify.cjs",dest,env=env)
        call(strategy,"node","input_guard.cjs","publish",vsrc,pins,dest,published/"strategy/value-2028.json",env=env)
    old,new=read(control/"value-2028.json"),read(candidate/"value-2028.json");prod=read(published/"strategy/value-2028.json")
    result["rosterValue"]={"controlVsPublished":value_compare(prod,old),"candidateVsControl":value_compare(old,new),"controlExact":old==prod}
    save();assert old==prod,"Roster Value control mismatch"
    print("PBP_V3_DOWNSTREAM="+json.dumps(result,sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","syn","profile","fit-research","scripts","out","control-grades","control-possession","candidate-grades","candidate-possession","grade-report","possession-report"):
        p.add_argument("--"+k,type=Path,required=True)
    run(p.parse_args())
