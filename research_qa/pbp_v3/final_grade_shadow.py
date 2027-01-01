"""V3 final four-defense-grade shadow using the real daily opportunity preview.
Exact published control before any change. Private scratch; aggregate only.
No partial lineup intervals or uncertain opportunity denominators accepted.
"""
import collections,copy,importlib,json,os
from pathlib import Path
import numpy as np
import phase2
import score_shadow as shadow
import partial_boards as boards
import pbp_daily_hooks as hooks
import pbp_recovery_stage as stage

def event_counts(events,n,metric):
    """Mirror pinned opportunity_events.counts, without replacing its control."""
    opp=np.bincount(events[:,2:7].ravel(),minlength=n)
    if metric in ("oreb","dreb"):
        wins=np.bincount(events[events[:,-2]==1,-1],minlength=n)
    else:
        keep=(events[:,-2]*events[:,-1]==0) if metric=="rim" else (events[:,-2]==1)
        wins=np.bincount(events[keep,2:7].ravel(),minlength=n)
    return np.column_stack((wins,opp))

def partial_counts(counts,records,day):
    a=counts.copy()
    for (_,i),(date,minutes,wins,lo,hi) in records.items():
        if date<=day and lo==hi:
            assert 0<=wins<=lo and 0<=i<len(a)
            a[i]+=[wins,lo]
    assert np.all(a>=counts)
    return a

def verify_changes(control,candidate,allowed):
    assert {k:v for k,v in control.items() if k!="grades"}=={k:v for k,v in candidate.items() if k!="grades"}
    assert control["grades"].keys()==candidate["grades"].keys()
    for k,row in control["grades"].items():
        other=candidate["grades"][k]
        assert row.keys()==other.keys()
        assert all(type(x)==int and 0<=x<=100 for x in other.values())
        assert all(row[s]==other[s] for s in row if s not in allowed)

def model_directory():
    # The production scratch overlay installs the V2 loader when
    # daily_defense is first imported. Python caches that module, so import
    # it once and reuse the installed loader. Never call defense_hook here.
    return Path(importlib.import_module("daily_defense").__file__).parent

def run(d,base,control,prev,old,new,day):
    from opportunity_preview import preview
    assert control==prev,"Actual published 20-grade V2 control mismatch"
    day=int(day.replace("-",""))
    source=hooks.source_root();roster=Path(os.environ["PBP_RECOVERY_ROSTER"])
    model=model_directory()
    doc=stage.read(roster)
    keys=[str(p[0])+":"+str(p[2]) for p in doc["players"]]
    assert set(keys)==set(base["grades"]) and len(keys)==5595
    full=collections.defaultdict(list);partial=collections.defaultdict(dict)
    def collect(metric,gid,rows,logs):
        full[metric].extend(boards.dated_rows(gid,rows,logs))
    def collect_partial(metric,gid,entries,teams,box,ids,frame,all_rows,kept,logs):
        rec,stats=boards.records_for_game(metric,gid,entries,teams,box,ids,frame,all_rows,kept,logs)
        assert not set(rec)&set(partial[metric])
        partial[metric].update(rec)
    result=phase2.run(source,roster,model,collect,collect_partial)
    assert result["exact_v2_controls"]==163
    assert {k:len(v) for k,v in full.items()}=={"rim":1329,"disruption":2447,"oreb":899,"dreb":899}
    assert all(len({g for g,i in partial[k]})==9 for k in ("oreb","dreb"))
    assert hooks.active(new)
    # The overlaid daily_defense import already installed recovery. The
    # exact per-metric grade and opportunity controls below verify it.
    candidate=copy.deepcopy(base)
    original_counts=stage.read(d/"opps.json")
    updated=copy.deepcopy(original_counts)
    team=shadow.kstate_team(doc);details={}
    import offensive_rebounding_v01 as shared
    for j,(metric,name) in enumerate(shadow.MODELS.items()):
        mod=importlib.import_module(name)
        fit=mod.fit(mod.load(old));data=mod.load(new)
        assert data[0]==keys
        raw={r["key"]:int(r["grade"]) for r in mod.score(data,fit,day)}
        assert raw=={k:base["grades"][k][metric] for k in keys},("base control",metric)
        counts=event_counts(data[3],len(keys),metric)
        assert np.array_equal(counts,[original_counts[k][j] for k in keys]),("opportunity control",metric)
        expanded=shadow.append_rows(data,full[metric])
        newcounts=event_counts(expanded[3],len(keys),metric)
        assert np.all(newcounts>=counts)
        if metric in ("oreb","dreb"):
            assert np.array_equal(shared.reconcile(expanded)[3],expanded[3])
            t=shared.totals(expanded,day)
            ref=boards.grade_array(shared,t,fit)
            assert np.array_equal(ref,[r["grade"] for r in mod.score(expanded,fit,day)])
            t,stats=boards.replace_fallback(expanded,t,partial[metric],"exact",day)
            assert stats["playerGames"]=={"oreb":162,"dreb":170}[metric]
            arr=boards.grade_array(shared,t,fit)
            newcounts=partial_counts(newcounts,partial[metric],day)
            after=dict(zip(keys,arr.tolist()))
        else:
            after={r["key"]:int(r["grade"]) for r in mod.score(expanded,fit,day)}
        stat=shadow.summary(raw,after,keys,team)
        assert stat["changed"]=={"rim":441,"disruption":688,"oreb":158,"dreb":260}[metric],("base sensitivity",metric,stat)
        assert after.keys()==raw.keys()
        for i,k in enumerate(keys):
            candidate["grades"][k][metric]=after[k]
            updated[k][j]=newcounts[i].tolist()
        details[metric]=dict(base=stat,addedObservedCounts=(newcounts-counts).sum(0).tolist())
    verify_changes(base,candidate,set(shadow.MODELS))
    file=d/"opps.json";original_bytes=file.read_bytes()
    try:
        file.write_text(json.dumps(updated,separators=(",",":")))
        final,_=preview(d,candidate)
    finally:
        file.write_bytes(original_bytes)
    verify_changes(control,final,set(shadow.MODELS))
    for metric in shadow.MODELS:
        before={k:control["grades"][k][metric] for k in keys}
        after={k:final["grades"][k][metric] for k in keys}
        details[metric]["final"]=shadow.summary(before,after,keys,team)
        if metric!="disruption":assert details[metric]["base"]==details[metric]["final"]
        print("V3_FINAL_GRADE "+metric+" "+json.dumps(details[metric],sort_keys=True),flush=True)
    report=dict(through=base["through"],publishedControlExact=True,profiles=len(keys),
        unchangedOtherSkills=16,metrics=details,playersChanged=sum(control["grades"][k]!=final["grades"][k] for k in keys),
        phase2ExactControls=163,partialLineupIntervalsIncluded=False,productionWrites=False)
    Path(os.environ["V3_FINAL_REPORT"]).write_text(json.dumps(report,indent=2,sort_keys=True))
    print("PBP_V3_FINAL_GRADES="+json.dumps(report,sort_keys=True),flush=True)
    if os.environ.get("V3_CANDIDATE_GRADES"):
        Path(os.environ["V3_CANDIDATE_GRADES"]).write_text(json.dumps(final,separators=(",",":")))
