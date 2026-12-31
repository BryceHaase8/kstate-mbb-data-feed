"""V3 isolated base-defense scoring sensitivity against the production V2 loader.
No changes to the final opportunity adjustment or published grade files.
"""
import argparse,collections,importlib,json,os,shutil,sys
from pathlib import Path
import numpy as np
import phase2
import pbp_daily_hooks as hooks
import pbp_recovery_stage as stage

MODELS={"rim":"rim_defense_v01","disruption":"disruption_v01","oreb":"offensive_rebounding_v01","dreb":"defensive_rebounding_v01"}

def kstate_team(doc):
    team="2306"
    if doc["teams"].get(team)!="Kansas State Wildcats":
        raise ValueError("Canonical Kansas State team identity mismatch")
    return team

def append_rows(data,extra):
    keys,names,logs,events,qa=data
    rows=np.asarray(extra,dtype=events.dtype)
    if rows.ndim!=2 or rows.shape[1]!=events.shape[1]:raise ValueError("Candidate row schema")
    if set(rows[:,1])&set(events[:,1]):raise ValueError("Duplicate game evidence")
    if np.any(rows[:,2:12]<0) or np.any(rows[:,2:12]>=len(keys)):raise ValueError("Candidate identity")
    merged=np.concatenate((events,rows))
    assert np.array_equal(merged[:len(events)],events)
    return keys,names,logs,merged,dict(qa,v3_candidate_games=len(set(rows[:,1])))

def summary(before,after,keys,team):
    a=np.asarray([before[k] for k in keys]);b=np.asarray([after[k] for k in keys]);d=np.abs(b-a)
    t=np.asarray([k.split(":")[1]==team for k in keys])
    assert len(a)==len(b)==len(keys) and np.all((b>=0)&(b<=100))
    return dict(players=len(keys),changed=int((d>0).sum()),atLeast3=int((d>=3).sum()),atLeast5=int((d>=5).sum()),
        atLeast10=int((d>=10).sum()),maxAbs=int(d.max()),medianAbs=float(np.median(d)),
        kstatePlayers=int(t.sum()),kstateChanged=int((d[t]>0).sum()),kstateMaxAbs=int(d[t].max()))

def run(root,old,roster,model,published):
    root,old,roster,model,published=map(Path.resolve,(root,old,roster,model,published))
    extra=collections.defaultdict(list)
    def collect(metric,gid,rows,logs):
        dates={g[2] for g in logs.values()};assert len(dates)==1
        date=int(dates.pop().replace("-",""))
        extra[metric].extend([[date,int(gid),*r] for r in rows])
    phase=phase2.run(root,roster,model,collect)
    assert len(extra["rim"])==1329 and len(extra["disruption"])==2447
    assert len({r[1] for r in extra["oreb"]})==len({r[1] for r in extra["dreb"]})==14
    # Match the actual live daily grade wrapper: historical publisher and old
    # historical roster, current canonical roster, active V2 recovery hook.
    data=root/"data";doc=stage.read(roster)
    shutil.copyfile(roster,data/"roster_2027_advanced.json")
    shutil.copyfile(data/"advanced_2027_recovery_v2_summary.json",root/"summary.json")
    os.environ.update(PBP_RECOVERY_STAGE=str(root),PBP_RECOVERY_SOURCE=str(root),
        PBP_RECOVERY_ROSTER=str(roster),PBP_RECOVERY_NEW_ROOT=str(root))
    hooks.defense_hook()
    prev=stage.read(published);day=phase["through"];assert prev["through"]==day
    keys=[str(p[0])+":"+str(p[2]) for p in doc["players"]]
    assert set(keys)==set(prev["grades"])
    team=kstate_team(doc)
    result={}
    for metric,name in MODELS.items():
        mod=importlib.import_module(name)
        fit=mod.fit(mod.load(old))
        control=mod.load(root)
        assert control[0]==keys
        candidate=append_rows(control,extra[metric])
        if metric in ("oreb","dreb"):
            import offensive_rebounding_v01 as shared
            checked=shared.reconcile(candidate)
            assert np.array_equal(checked[3],candidate[3]),"Board qualification or fallback mismatch"
            a=shared.totals(control,int(day.replace("-","")));b=shared.totals(candidate,int(day.replace("-","")))
            # Total recorded rebounds and minutes never change; additional
            # games transfer from estimated to observed sample exactly once.
            assert np.array_equal(a["boards"],b["boards"]) and np.array_equal(a["minutes"],b["minutes"])
            assert np.all(b["extraMin"]<=a["extraMin"]) and np.all(b["extraWins"]<=a["extraWins"])
            assert np.array_equal(a["wins"]+a["extraWins"],b["wins"]+b["extraWins"])
        date=int(day.replace("-",""))
        before={r["key"]:r["grade"] for r in mod.score(control,fit,date)}
        after={r["key"]:r["grade"] for r in mod.score(candidate,fit,date)}
        assert before.keys()==after.keys()==set(keys)
        # Disruption receives a separate final opportunity adjustment; don't
        # compare its base score to the final published grade.
        mismatch=sum(before[k]!=prev["grades"][k][metric] for k in keys)
        if metric!="disruption":assert mismatch==0,(metric,mismatch)
        result[metric]=dict(summary(before,after,keys,team),
            addedEvents=len(extra[metric]),addedGames=len({r[1] for r in extra[metric]}),
            baselineEvents=len(control[3]),publishedBaseMismatches=mismatch,
            finalGradeComparable=metric!="disruption")
        print("V3_BASE_SCORE_METRIC "+metric+" "+json.dumps(result[metric],sort_keys=True),flush=True)
    return dict(through=day,metrics=result,phase2ExactControls=phase["exact_v2_controls"],
                productionWrites=False,finalOpportunityAdjustment=False,partialBoardGamesIncluded=False,
                possessionChanged=False)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","old","roster","model","published","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();r=run(a.root,a.old,a.roster,a.model,a.published)
    a.out.write_text(json.dumps(r,indent=2,sort_keys=True));print("PBP_V3_BASE_SCORE="+json.dumps(r,sort_keys=True),flush=True)
