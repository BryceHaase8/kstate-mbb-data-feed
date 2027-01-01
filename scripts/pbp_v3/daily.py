"""Dynamic V3 adapters for the existing matched daily model entrypoints."""
import collections,importlib,json,os
from pathlib import Path
import numpy as np
import pbp_daily_hooks as hooks
import pbp_recovery_stage as stage
from . import POLICY,phase2,boards,decisions,reconcile,prior

MODELS={"rim":"rim_defense_v01","disruption":"disruption_v01","oreb":"offensive_rebounding_v01","dreb":"defensive_rebounding_v01"}
def inputs(root,model):
    root=Path(root).resolve()
    assert hooks.active(root),"V3 requires the active matched V2 snapshot"
    source=hooks.source_root()
    roster=Path(os.environ["PBP_RECOVERY_ROSTER"])
    logs,records=hooks.evidence()
    doc=stage.read(roster)
    live=stage.read(root/"data/roster_2027_advanced.json")
    assert stage.digest(doc)==stage.digest(live),"V3 roster identity mismatch"
    meta=stage.read(source/"data/advanced_2027_recovery_v2_summary.json")
    assert meta["policy"]==stage.POLICY
    assert len(records)==meta["sidecarGames"]
    manifest=stage.read(root/"public/portal_game_logs_2027/manifest.json")
    assert manifest["latestGameDate"]==meta["through"]
    return source,roster,doc,int(meta["through"].replace("-","")),Path(model).resolve()

def log(mode,report):
    print("PBP_V3_DAILY="+json.dumps(dict(policy=POLICY,mode=mode,**report),sort_keys=True),flush=True)

def collect_defense(root,model):
    source,roster,doc,day,model=inputs(root,model)
    full=collections.defaultdict(list);partial=collections.defaultdict(dict)
    def collect(metric,gid,rows,logs):
        full[metric].extend(boards.dated_rows(gid,rows,logs))
    def collect_partial(metric,gid,entries,teams,box,ids,frame,all_rows,kept,logs):
        rec,stats=boards.records_for_game(metric,gid,entries,teams,box,ids,frame,all_rows,kept,logs)
        assert not set(rec)&set(partial[metric])
        partial[metric].update(rec)
    qa=phase2.run(source,roster,model,collect,collect_partial)
    assert qa["exact_v2_controls"]==qa["clock_qualified_games"]
    assert qa["through"].replace("-","")==str(day)
    for metric in MODELS:
        assert all(r[0]<=day for r in full[metric])
        assert not {r[1] for r in full[metric]}&{g for g,i in partial[metric]}
    return doc,day,full,partial,qa

def append_rows(data,extra):
    keys,names,logs,events,qa=data
    if not len(extra):return data
    rows=np.asarray(extra,dtype=events.dtype)
    if rows.ndim!=2 or rows.shape[1]!=events.shape[1]:raise ValueError("Candidate row schema")
    if set(rows[:,1])&set(events[:,1]):raise ValueError("Duplicate game evidence")
    if np.any(rows[:,2:12]<0) or np.any(rows[:,2:12]>=len(keys)):raise ValueError("Candidate identity")
    merged=np.concatenate((events,rows))
    assert np.array_equal(merged[:len(events)],events)
    return keys,names,logs,merged,dict(qa,v3_candidate_games=len(set(rows[:,1])))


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


def grade_score(old,new,day,model):
    doc,cutoff,full,partial,qa=collect_defense(new,model)
    assert day==cutoff
    keys=[str(p[0])+":"+str(p[2]) for p in doc["players"]]
    result={k:[] for k in keys};report={}
    import offensive_rebounding_v01 as shared
    for metric,name in MODELS.items():
        mod=importlib.import_module(name)
        fit=mod.fit(mod.load(old))
        base=mod.load(new)
        assert base[0]==keys
        candidate=append_rows(base,full[metric])
        if metric in ("oreb","dreb"):
            assert np.array_equal(shared.reconcile(candidate)[3],candidate[3])
            t=shared.totals(candidate,day)
            baseline=boards.grade_array(shared,t,fit)
            assert np.array_equal(baseline,[r["grade"] for r in mod.score(candidate,fit,day)])
            t,stats=boards.replace_fallback(candidate,t,partial[metric],"exact",day)
            grades=dict(zip(keys,boards.grade_array(shared,t,fit).tolist()))
            report[metric]=dict(addedEvents=len(full[metric]),exactPartialPlayerGames=stats["playerGames"],
                                heldPartialPlayerGames=stats["uncertainPlayerGames"])
        else:
            grades={r["key"]:int(r["grade"]) for r in mod.score(candidate,fit,day)}
            report[metric]=dict(addedEvents=len(full[metric]))
        assert grades.keys()==result.keys() and all(type(x)==int and 0<=x<=100 for x in grades.values())
        for k in keys:result[k].append(grades[k])
    log("defense",dict(through=qa["through"],clockQualified=qa["exact_v2_controls"],metrics=report))
    return result

def opportunity_counts(root,after,model):
    doc,day,full,partial,qa=collect_defense(root,model)
    after=int(after)
    keys=[str(p[0])+":"+str(p[2]) for p in doc["players"]]
    result={k:[] for k in keys}
    for metric,name in MODELS.items():
        base=importlib.import_module(name).load(root)
        assert base[0]==keys
        candidate=append_rows(base,full[metric])
        ev=candidate[3]
        a=event_counts(ev[(ev[:,0]>after)&(ev[:,0]<=day)],len(keys),metric)
        if metric in ("oreb","dreb"):
            a=partial_counts(a,{k:v for k,v in partial[metric].items() if v[0]>after},day)
        for k,row in zip(keys,a.tolist()):result[k].append(row)
    return result

def possession_prior(root,keys,logs,games,base,model):
    from possession_model import aggregate
    source,roster,doc,day,model=inputs(root,model)
    assert keys==[str(p[0])+":"+str(p[2]) for p in doc["players"]]
    official=prior.official_records(root,doc["teams"])
    current=aggregate(logs,len(keys),day)[:,0]
    current_check=np.zeros(len(keys));idx={k:i for i,k in enumerate(keys)}
    for (_,k),(date,m) in official.items():
        if k in idx and date<=day and m>0:current_check[idx[k]]+=m
    assert np.allclose(current_check,current,rtol=0,atol=1e-7)
    fixed,legacy=reconcile.reconcile(keys,base,reconcile.reconstruct(root,keys,games),official,
        hooks.pub.load_box(root/"data/advanced_2027_player_box.csv.gz"),day)
    assert np.all(aggregate(fixed,len(keys),day)[:,0]<=current+1e-7),"Unreconciled prior minutes"
    rows=[]
    def collect(gid,exact,game_logs):
        dates={r[2] for r in game_logs.values()};assert len(dates)==1
        stamp=int(dates.pop().replace("-",""))
        for i,(m,o,d) in sorted(exact.items()):rows.append([str(gid),stamp,keys[i],m,o,d])
    qa=decisions.run(source,roster,model,model,collect)
    expanded=prior.augment(keys,games,fixed,rows,official,day)
    expanded,guard=prior.guard_minutes(keys,fixed,expanded,current,day)
    assert guard["baselineOverCapPlayers"]==0
    assert np.all(aggregate(expanded,len(keys),day)[:,0]<=current+1e-7)
    log("possession",dict(through=qa["through"],legacy=legacy,minuteGuard=guard,
                          proposedRows=len(rows),lineupGames=len(games)))
    return expanded
