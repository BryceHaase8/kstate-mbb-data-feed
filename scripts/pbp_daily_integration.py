#!/usr/bin/env python3
"""Run exact pinned daily entry points in isolated scratch; never publish.
Small, checked source overlays allow same-date shadow comparison only.
"""
import argparse,json,os,subprocess,sys,shutil,tempfile
from pathlib import Path
import pbp_recovery_stage as stage

def git(repo,*args):return subprocess.check_output(["git","-C",str(repo),*args]).decode().strip()
def replace(path,old,new):
    s=path.read_text()
    if s.count(old)!=1:raise ValueError("Pinned entry point changed: "+str(path)+" "+old[:60])
    path.write_text(s.replace(old,new))
def copy_models(src,dst):
    shutil.copytree(src,dst)
def prep_grade(d):
    f=d/"daily_publish.py"
    replace(f,"from daily_inputs import overlay","from daily_inputs import overlay\nimport pbp_daily_hooks as recovery")
    replace(f,"tree=overlay(repo,rev,file)","tree=recovery.attach(new,repo,rev,file)")
    # Only in the shadow copy. Keep all prior date/identity and distribution
    # gates; caller compares candidate to independently replayed control.
    replace(f,"if mode=='verify' and day==prev['through']:", "if mode=='verify' and day==prev['through'] and not os.environ.get('PBP_RECOVERY_STAGE'):")
    for name,anchor in [("daily_defense.py","import importlib,json,sys"),("opportunity_events.py","import importlib,json,sys")]:
        replace(d/name,anchor,anchor+"\nimport pbp_daily_hooks\npbp_daily_hooks.defense_hook()")
def prep_possession(d):
    f=d/"possession_daily.py"
    replace(f,"import pickle","import pickle\nimport pbp_daily_hooks as recovery")
    replace(f,"keys,logs,games=load(root)","keys,logs,games=load(root) if reference else recovery.possession_load(load,root)")
    replace(f,"b=Model(keys,logs,games,history,boards(root,keys,games),prior,ctx)","board_data=boards(root,keys,games) if reference else recovery.possession_boards(boards,root,keys,games)\n        b=Model(keys,logs,games,history,board_data,prior,ctx)")
def compare(old,new,field):
    assert old["season"]==new["season"]==2027
    assert old["through"]==new["through"] and old["count"]==new["count"]
    a,b=old[field],new[field];assert a.keys()==b.keys()
    if field=="grades":
        fields=set(next(iter(a.values())))
        assert len(fields)==20 and all(set(v)==fields for v in b.values())
        return {s:stats([a[k][s] for k in a],[b[k][s] for k in a]) for s in sorted(fields)}
    return stats(list(a.values()),[b[k] for k in a])
def stats(a,b):
    assert all(type(x)==int and 0<=x<=100 for x in b)
    d=[abs(x-y) for x,y in zip(a,b)]
    return dict(changed=sum(x>0 for x in d),atLeast5=sum(x>=5 for x in d),atLeast10=sum(x>=10 for x in d),maxAbs=max(d))
def run(a, downstream=None):
    for key in ("repo","syn","defense","battle","published","history","out"):
        setattr(a,key,getattr(a,key).resolve())
    assert not a.out.exists()
    a.out.mkdir(parents=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",OPPORTUNITY_MODE="verify",PYTHONPATH=str(Path(__file__).resolve().parent))
    env.pop("OPPORTUNITY_RESEARCH",None)
    for k in list(env):
        if k.startswith("PBP_RECOVERY_"):env.pop(k)
    def call(cwd,args,e=env):subprocess.run([sys.executable,*map(str,args)],cwd=cwd,env=e,check=True)
    with tempfile.TemporaryDirectory() as tmp:
        w=Path(tmp);src=w/"strict";src.mkdir()
        with subprocess.Popen(["git","-C",str(a.repo),"archive",a.espn,"public/portal_game_logs_2027","public/portal_shots_2027","public/portal_onoff_2027","public/portal_positions_2027","data/advanced_2027_pbp","data/advanced_2027_verified_games","data/advanced_2027_player_box.csv.gz","data/roster_2027_advanced.json"],stdout=subprocess.PIPE) as p:
            subprocess.run(["tar","-x","-C",str(src)],stdin=p.stdout,check=True)
            if p.wait():raise ValueError("Missing strict archive")
        roster=w/"roster.json"
        roster.write_bytes(subprocess.check_output(["git","-C",str(a.repo),"show",a.roster+":research_data/staged/roster_2027_fast_ready.json"]))
        st=w/"stage";summary=stage.build(src,st,roster)
        print("DAILY_STAGE="+json.dumps(summary,sort_keys=True),flush=True)
        assert summary["through"]==a.day
        candidate_env=dict(env,PBP_RECOVERY_STAGE=str(st),PBP_RECOVERY_SOURCE=str(src),PBP_RECOVERY_ESPN=a.espn,PBP_RECOVERY_ROSTER=str(roster))
        # The existing date selector is still authoritative in each entry point.
        controls=w/"controls";controls.mkdir()
        candidates=w/"candidates";candidates.mkdir()
        for d in (controls,candidates):shutil.copyfile(a.published/"grades.json",d/"grades.json")
        published=stage.read(a.published/"grades.json")
        assert published["through"]==a.day
        call(a.defense,["daily_publish.py",a.repo,a.syn,a.espn,a.synpin,a.roster,controls/"grades.json"])
        old=stage.read(controls/"grades.json")
        assert old==published,"Daily grade control mismatch"
        # Verify mode can no-op only if cutoff mismatch; exact output check
        # below plus logged verified same-day replay establishes execution.
        d=w/"defense";copy_models(a.defense,d);prep_grade(d)
        call(d,["daily_publish.py",a.repo,a.syn,a.espn,a.synpin,a.roster,candidates/"grades.json"],candidate_env)
        new=stage.read(candidates/"grades.json")
        g=compare(old,new,"grades")
        print("DAILY_GRADE_COMPARISON="+json.dumps(g,sort_keys=True),flush=True)
        result=dict(stage=summary,gradeControlExact=True,gradeChanges=g,gradePlayersChanged=sum(old["grades"][k]!=new["grades"][k] for k in old["grades"]))
        stage.pub.save_json(a.out/"summary.json",result)
        # Existing prior and reference fit; reference remains entirely strict.
        prior=w/"fit"
        call(a.battle,["possession_history.py",a.history,prior])
        for label,folder,e in [("control",a.battle,env),("candidate",w/"battle",candidate_env)]:
            if label=="candidate":copy_models(a.battle,folder);prep_possession(folder)
            dest=w/label;dest.mkdir()
            call(folder,["possession_daily.py",a.repo,a.syn,a.espn,a.synpin,a.roster,prior,dest/"result","--bootstrap"],e)
        oldp=stage.read(w/"control/result/possession.json");newp=stage.read(w/"candidate/result/possession.json")
        assert oldp==stage.read(a.published/"possession.json"),"Daily possession control mismatch"
        result.update(possessionControlExact=True,possessionChanges=compare(oldp,newp,"possessionBattle"))
        stage.pub.save_json(a.out/"summary.json",result)
        print("DAILY_RECOVERY_SUMMARY="+json.dumps(result,sort_keys=True),flush=True)
        if a.expected:
            assert summary["added"]=={"shots":35,"positions":211,"onoff":60}
            assert result["gradePlayersChanged"]==3766
            assert {k:g[k]["atLeast5"] for k in g if g[k]["atLeast5"]}=={"creation":4,"disruption":778,"dreb":14,"finishing":66,"making":140,"offball":128,"oreb":3,"pressure":58,"rim":586,"selection":112,"touch":165}
            assert result["possessionChanges"]=={"changed":1534,"atLeast5":195,"atLeast10":15,"maxAbs":15}
        if downstream is not None:
            downstream(a,w,src,st,candidates/"grades.json",w/"candidate/result/possession.json",result)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","syn","defense","battle","published","history","out"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("espn","synpin","roster","day"):p.add_argument("--"+k,required=True)
    p.add_argument("--expected",action="store_true")
    run(p.parse_args())
