#!/usr/bin/env python3
"""Exact final-grade shadow replay and separate public-feed compatibility audit.
All Git trees and shadow caches are local to the runner. Never publish anything."""
import phase3 as q
import phase2 as p
import audit as a
from collections import Counter, defaultdict
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import importlib, json, os, shutil, subprocess, sys, tempfile
import numpy as np
pub=a.pub
DAY="2026-12-28"
PIN="4c24858ad3a647a01e5a5498f59d5dfd2762b31b"
SYN="d74ce4b9e0ddf3f279ceaf277e5fb45b8d89fa59"
REPO=Path(sys.argv[8]).resolve()
DEF=Path(sys.argv[9]).resolve()
FEED=Path(sys.argv[10]).resolve()
KEYS=q.KEYS
assert len(KEYS)==5595
sys.path.insert(0,str(DEF))
import daily_publish, opportunity_preview, opportunity_events
SKILLS=daily_publish.SKILLS
OUT=a.OUT
OUT.mkdir(parents=True,exist_ok=True)
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,separators=(",",":"),allow_nan=False))
def git(*args,env=None):
    return subprocess.check_output(["git","-C",str(REPO),*map(str,args)],env=env).decode().strip()
original_roster=json.loads(git("show",PIN+":data/roster_2027_advanced.json"))
roles={str(r[0]):r for r in original_roster["players"]}

def validate_new_shots(gid,shot,box):
    # A miss cannot be assisted; source athlete 2 can be the blocker.
    # Preserve all existing public shots; normalize only newly accepted rows.
    clean={}
    for pid,rs in shot.items():
        out=[]
        for raw in rs:
            r=list(raw)
            assert r[0]==gid and r[1]==box[pid]["team"] and r[3] in (2,3) and r[4] in (0,1)
            if not r[4]:r[7]=None
            if r[7] is not None:
                aid=r[7]
                if aid==pid or aid not in box or box[aid]["team"]!=r[1]:return None
            if (r[3]==2)!=(r[8] in ("Rim","Short Paint","Midrange")):return None
            out.append(r)
        clean[pid]=out
    return clean
def cache_record(gid,shot,line):
    return dict(schemaVersion=1,season=2027,gameId=gid,shots=shot,lineup=line,
                qa=dict(shotsVerified=shot is not None,lineupVerified=line is not None))
def shadow(root):
    full=root/"full-cache";pos=root/"pos-cache"
    full.mkdir(parents=True);pos.mkdir()
    for f in a.cache.glob("*.json"):
        os.link(f,full/f.name);os.link(f,pos/f.name)
    new=Counter();errors=Counter()
    for f in sorted(a.games.glob("*.csv.gz")):
        gid=f.name[:-7];target=a.cache/(gid+".json")
        old=json.loads(target.read_text()) if target.exists() else {}
        if old.get("lineup") is not None:continue
        box=a.boxes.get(gid)
        if not box:continue
        es,b,fix=p.prepare(gid,pub.read_csv(f),box)
        shot,sr=p.shot_candidate(gid,es,b,old,box,fix)
        if shot is None:continue
        if old.get("shots") is None:
            shot=validate_new_shots(gid,shot,b)
            if shot is None:errors["new_shot_assist_or_zone_contract"]+=1;continue
            new["shots"]+=1
        else:shot=old["shots"] # protect accepted shots exactly
        L,why=pub.lineup_game(gid,es,b,shot,roles);amb={}
        if L is None and why in ("incomplete_substitution_batch","not_five_active"):
            adj,amb,_,_=p.reconcile(es,b)
            if adj is not None:L,why=pub.lineup_game(gid,adj,b,shot,roles)
        if L is not None:
            # In every candidate require exact team clock and all five
            # role-minute sums. No uncertain statistical payload in full cache.
            teams={v["teamId"] for v in L.values()}
            dur=40+max(0,max(int(e["period_number"]) for e in es)-2)*5
            for t in teams:
                rr=[v for v in L.values() if v["teamId"]==t]
                assert abs(sum(v["stats"]["on"]["minutes"] for v in rr)-5*dur)<.005
                for i in range(5):assert abs(sum(v["positions"][i] for v in rr)-dur)<.005
                for v in rr:assert abs(sum(v["positions"])-v["stats"]["on"]["minutes"])<.001
            new["positions"]+=1
            if not amb:new["onoff"]+=1
        # Atomic replacement avoids modifying the hardlinked immutable source.
        if old.get("shots") is None or L is not None:
            pub.save_json(full/(gid+".json"),cache_record(gid,shot,L if not amb else None))
            pub.save_json(pos/(gid+".json"),cache_record(gid,shot,L))
    before=pub.consolidate(a.cache,roles)
    shots,onoff,_,ns,nl=pub.consolidate(full,roles)
    _,_,positions,_,np_=pub.consolidate(pos,roles)
    assert (ns,nl,np_)==(2187+new["shots"],1778+new["onoff"],1778+new["positions"])
    def public(k):
        src=a.ROOT/"public"/f"portal_{k}_2027"
        docs=[json.loads(f.read_text()) for f in sorted(src.glob(k+"_*.json"))]
        assert len(docs)==128
        return src,docs
    result={}
    for i,(k,players,n) in enumerate((("shots",shots,ns),("onoff",onoff,nl),("positions",positions,np_))):
        src,docs=public(k);actual={pid:r for d in docs for pid,r in d["players"].items()}
        # Existing cache aggregation must match public data exactly.
        mismatch=sum(actual.get(pid)!=before[i].get(pid) for pid in actual.keys()|before[i].keys())
        result[k]={"baselinePlayers":len(actual),"candidatePlayers":len(players),"baselineAggregationMismatches":mismatch,"candidateGames":n}
        if k=="shots":
            original={str(g) for rows in actual.values() for g,*_ in rows}
            for pid,oldrows in actual.items():
                assert [r for r in players.get(pid,[]) if r[0] in original]==oldrows
            assert not (original & {g for g in {r[0] for rr in shots.values() for r in rr} if g not in original})
        if k=="onoff":
            for pid,oldrow in actual.items():
                assert pid in players and players[pid]["games"]>=oldrow["games"]
        # Original schema/fields retained. Position-only coverage explicitly
        # signaled in the manifest; legacy reader must remain unchanged for v1.
        target=root/"candidate"/"public"/src.name
        for d in docs:
            d["players"]={pid:r for pid,r in players.items() if int(pid)%128==d["shard"]}
            write(target/(k+"_"+str(d["shard"]).zfill(3)+".json"),d)
        m=json.loads((src/"manifest.json").read_text())
        m["gamesVerified"]=n
        m["qa"]["verifiedShotGames"]=ns;m["qa"]["verifiedFivePlayerGames"]=nl
        m["qa"]["verifiedPositionGames"]=np_
        m[{"shots":"playersWithShots","onoff":"playersWithVerifiedGameSplits","positions":"playersWithRoleTime"}[k]]=len(players)
        if k=="positions":
            m["coveragePolicy"]="independent_position_minutes_v2"
            m["method"]="Verified five-player clock intervals; position minutes independent of event attribution"
        write(target/"manifest.json",m)
    # Exact baseline originals protected on disk, no source file mutated.
    for f in a.cache.glob("*.json"):
        old=json.loads(f.read_text());x=json.loads((full/f.name).read_text());y=json.loads((pos/f.name).read_text())
        if old["shots"] is not None:assert x["shots"]==y["shots"]==old["shots"]
        if old["lineup"] is not None:assert x["lineup"]==y["lineup"]==old["lineup"]
    return root/"candidate",dict(added=dict(new),rejected=dict(errors),feeds=result)

def tree(rosterfile,shots=None):
    # Same local-only Git index overlay as production; add candidate shot
    # shards, never candidate on/off/positions to this grade-specific tree.
    with tempfile.TemporaryDirectory() as temp:
        env=dict(os.environ,GIT_INDEX_FILE=temp+"/index")
        git("read-tree",PIN,env=env)
        files=[(rosterfile,"data/roster_2027_advanced.json")]
        if shots:
            files.extend((f,"public/portal_shots_2027/"+f.name) for f in sorted(shots.glob("*.json")))
        for file,rel in files:
            oid=git("hash-object","-w",file,env=env)
            git("update-index","--add","--cacheinfo","100644,"+oid+","+rel,env=env)
        return git("write-tree",env=env)

def compare(old,new):
    assert set(old)==set(new)==set(KEYS)
    d=np.array([new[k]-old[k] for k in KEYS])
    return dict(changed=int((d!=0).sum()),atLeast5=int((abs(d)>=5).sum()),atLeast10=int((abs(d)>=10).sum()),meanAbs=round(float(abs(d).mean()),3),maxAbs=int(abs(d).max()),kstateMaxAbs=int(max(abs(d[i]) for i,k in enumerate(KEYS) if k.endswith(":2306"))))
def column(obj,skill):return {k:r[skill] for k,r in obj["grades"].items()}

def core_models(events):
    mods={"rim":q.rim_defense_v01,"disruption":q.disruption_v01,"oreb":q.offensive_rebounding_v01,"dreb":q.defensive_rebounding_v01}
    old_data={};new_data={};cores=[{},{}]
    for m,mod in mods.items():
        fit=mod.fit(mod.load(q.OLD));base=mod.load(a.ROOT)
        assert list(base[0])==KEYS
        arr=np.asarray(events[m],dtype=np.int64)
        extended=(*base[:3],np.concatenate((base[3],arr),axis=0) if len(arr) else base[3].copy(),base[4])
        old_data[m]=base;new_data[m]=extended
        for i,data in enumerate((base,extended)):
            rows=mod.score(data,fit,q.DAY)
            assert [r["key"] for r in rows]==KEYS
            for r in rows:cores[i].setdefault(r["key"],[]).append(int(r["grade"]))
    opps=[]
    # Use exact production opportunity counts, on metric-specific verified arrays.
    for data in (old_data,new_data):
        with ExitStack() as stack:
            for m,mod in mods.items():stack.enter_context(patch.object(mod,"load",return_value=data[m]))
            opps.append(opportunity_events.counts(a.ROOT))
    return cores,opps

def grade_replay(run,src,espn_tree,core,opps,prev,base=None):
    run.mkdir();(run/"new").symlink_to(src,target_is_directory=True)
    env=dict(os.environ,REPLAY_PRIVATE_DIR=str(run),OPENBLAS_NUM_THREADS="1",GRADE_ESPN=espn_tree,GRADE_SYN=SYN,GRADE_DATE=DAY,OPPORTUNITY_RESEARCH="1")
    if base:env["GRADE_BASE"]=str(base)
    else:env.pop("GRADE_BASE",None)
    node=["node","--max-old-space-size=4800"]
    def call(args,output=None):
        subprocess.run(args,cwd=DEF,env=env,stdout=output,check=True)
    if base is None:
        with (run/"inputs.json").open("w") as f:call(node+["bayes_inputs.cjs",str(REPO),str(q.SYN)],f)
    folder=run/"refresh"
    call(node+["replay_extract.cjs",str(REPO),str(q.SYN),str(folder)])
    for group in ("shots","actions","roles"):call(node+["replay_score.cjs",str(run),group])
    write(folder/"defense.json",core)
    raw=daily_publish.assemble(folder,json.loads((src/"data/roster_2027_advanced.json").read_text()),DAY,prev)
    with (run/"sy.json").open("w") as f:call(node+["opportunity_counts.cjs",str(folder),DAY],f)
    write(run/"opps.json",opps)
    result,_=opportunity_preview.preview(run,raw)
    assert result["count"]==5595 and result["through"]==DAY
    assert set(result["grades"])==set(KEYS)
    assert all(set(g)==set(SKILLS) and all(type(n)==int and 0<=n<=100 for n in g.values()) for g in result["grades"].values())
    return result

def possession_compare(extra,decisions):
    prior=q.possession_history.fit(q.possession_history.source(q.HISTORY))
    ctxref=q.context(q.REF,20261207,"cd146cfaa274c3e3bba2c4c3067eae1fa1b21dff")
    *_,ref=q.make_model(q.REF,prior,ctxref)
    scale=q.possession_release.anchor(ref)
    ctx=q.context(a.ROOT,q.DAY,SYN)
    keys,logs,games,hist,boards,b=q.make_model(a.ROOT,prior,ctx)
    assert list(keys)==KEYS
    assert not ({g[1] for g in games}&{g[1] for g in extra})
    x=np.asarray(decisions,float)
    newboards=np.concatenate((boards,x),axis=0) if len(x) else boards
    candidate=q.possession_model.Model(keys,logs,sorted([*games,*extra]),hist,newboards,prior,ctx)
    _,old=q.possession_release.score(b,q.DAY,scale)
    _,new=q.possession_release.score(candidate,q.DAY,scale)
    old=dict(zip(keys,old.tolist()));new=dict(zip(keys,new.tolist()))
    published=json.loads((FEED/"possession.json").read_text())
    assert published["through"]==DAY
    return dict(controlVsPublished=compare(published["possessionBattle"],old),candidateVsControl=compare(old,new),baselineGames=len(games),addedGames=len(extra))

def main():
    summary={"scope":"Shadow only; exact production pins and final opportunity adjustment. Grade replay overlays recovered shots and metric-specific defense events; retains original On/Off/Positions for the other grade inputs pending reader/site integration. Separate public shadow tests all three. Live ESPN probes and relaxed thresholds excluded."}
    def save():write(OUT/"phase4-summary.json",summary)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        try:
            candidate,summary["publicShadow"]=shadow(work)
            # Actual existing reader and isolated v2 compatibility adapter.
            auditjs=Path(__file__).with_name("reader_audit.cjs")
            raw=subprocess.check_output(["node",str(auditjs),str(DEF/"pbp_extract.cjs"),str(a.ROOT),str(candidate),str(a.ROOT/"data/roster_2027_advanced.json")])
            summary["reader"]=json.loads(raw)
            save()
            print("SHADOW_CONTRACT="+json.dumps({k:summary[k] for k in ("publicShadow","reader")}),flush=True)
        except Exception as e:
            import traceback;traceback.print_exc();summary["shadowError"]=type(e).__name__+":"+str(e);save();raise
        # Local snapshot for opportunity adjustment: same factual/roster input,
        # only the recovered shot shards differ.
        (candidate/"data").symlink_to(a.ROOT/"data",target_is_directory=True)
        (candidate/"public/portal_game_logs_2027").symlink_to(a.ROOT/"public/portal_game_logs_2027",target_is_directory=True)
        events,battle,decisions,counts,failures=q.collect()
        summary["candidateModelGames"]=dict(counts);save()
        prev=json.loads((FEED/"grades.json").read_text())
        assert prev["through"]==DAY and prev["count"]==5595
        cores,opps=core_models(events)
        rosterfile=a.ROOT/"data/roster_2027_advanced.json"
        btree=tree(rosterfile);ctree=tree(rosterfile,candidate/"public/portal_shots_2027")
        control=grade_replay(work/"control",a.ROOT,btree,cores[0],opps[0],prev)
        summary["gradeControlVsPublished"]={s:compare(column(prev,s),column(control,s)) for s in SKILLS}
        save()
        print("GRADE_CONTROL_PARITY="+json.dumps(summary["gradeControlVsPublished"]),flush=True)
        expanded=grade_replay(work/"expanded",candidate,ctree,cores[1],opps[1],prev,work/"control")
        summary["gradeCandidateVsControl"]={s:compare(column(control,s),column(expanded,s)) for s in SKILLS}
        summary["gradePlayersChanged"]=sum(control["grades"][k]!=expanded["grades"][k] for k in KEYS)
        save()
        print("FINAL_GRADE_COMPARISON="+json.dumps(summary["gradeCandidateVsControl"]),flush=True)
        summary["possession"]=possession_compare(battle,decisions);save()
        print("PBP_PHASE4_SUMMARY="+json.dumps(summary,sort_keys=True),flush=True)
        # Exact controls are mandatory for release; report deviations, do not
        # overwrite the published reference or pretend a mismatched replay passes.
        assert all(v["changed"]==0 for v in summary["gradeControlVsPublished"].values()),"Published grade parity mismatch"
        assert summary["possession"]["controlVsPublished"]["changed"]==0,"Published possession parity mismatch"
        assert all(v["baselineAggregationMismatches"]==0 for v in summary["publicShadow"]["feeds"].values()),"Public aggregate parity mismatch"
if __name__=="__main__":main()
