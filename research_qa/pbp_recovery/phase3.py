#!/usr/bin/env python3
"""Frozen production-model core sensitivity on metric-specific recovered games.
No source/cache writes. All candidates remain shadow research."""
from collections import Counter, defaultdict
from pathlib import Path
import json, sys, subprocess, pickle
import numpy as np
# phase2 uses argv[3] as path for the two pinned replay modules.
import phase2 as p
import audit as a
import rim_defense_v01, disruption_v01, offensive_rebounding_v01, defensive_rebounding_v01
import possession_model, possession_history, possession_release, battle_data, rim_defense_data
DAY=20261228
OLD=Path(sys.argv[4]).resolve()
REF=Path(sys.argv[5]).resolve()
HISTORY=Path(sys.argv[6]).resolve()
SYN=Path(sys.argv[7]).resolve()
roster_doc=json.loads((a.ROOT/"data/roster_2027_advanced.json").read_text())
KEYS=[str(r[0])+":"+str(r[2]) for r in roster_doc["players"]]
IDS={k:i for i,k in enumerate(KEYS)}
assert len(IDS)==5595==len(KEYS)
p.ids=IDS
NAME={str(r[0])+":"+str(r[2]):r[1] for r in roster_doc["players"]}
pub=a.pub
def report(old,new,exposure=None):
    old=np.asarray(old,dtype=int);new=np.asarray(new,dtype=int)
    d=new-old;ad=np.abs(d);regular=exposure>=250 if exposure is not None else np.ones(len(d),bool)
    def one(mask):
        x=ad[mask]
        return dict(n=len(x),changed=int((x>0).sum()),atLeast5=int((x>=5).sum()),atLeast10=int((x>=10).sum()),meanAbs=round(float(x.mean()),3),p90Abs=float(np.percentile(x,90)),maxAbs=int(x.max()))
    return dict(all=one(np.ones(len(d),bool)),regular=one(regular),topChanges=[dict(key=KEYS[i],player=NAME[KEYS[i]],old=int(old[i]),new=int(new[i]),delta=int(d[i])) for i in np.argsort(-ad,kind="stable")[:12]],kstate=[dict(key=k,player=NAME[k],old=int(old[i]),new=int(new[i]),delta=int(d[i])) for i,k in enumerate(KEYS) if k.endswith(":2306")])
def game_meta(gid):
    by=a.logs.get(gid,{})
    teams=sorted({t for _,t in by})
    if len(teams)!=2:return None
    vals=[]
    for t in teams:
        rows=[r for (_,s),r in by.items() if s==t]
        if not rows:return None
        vals.append(rows[0])
    days={int(r[2].replace("-","")) for r in vals}
    if len(days)!=1:return None
    tot=p.box_totals(gid,teams)
    if tot is None:return None
    venue=({"home":1,"away":-1}.get(vals[0][5],0)-{"home":1,"away":-1}.get(vals[1][5],0))/2
    return days.pop(),teams,venue,tot
def collect():
    events={m:[] for m in ("rim","disruption","oreb","dreb")}; battle=[]; decisions=[]; counts=Counter(); failures=Counter()
    for f in sorted(a.games.glob("*.csv.gz")):
        gid=f.name[:-7]; cp=a.cache/(gid+".json")
        old=json.loads(cp.read_text()) if cp.exists() else {}
        if old.get("lineup") is not None:continue
        raw=pub.read_csv(f);box=a.boxes.get(gid)
        if not box:continue
        es,b,fix=p.prepare(gid,raw,box)
        sh,sr=p.shot_candidate(gid,es,b,old,box,fix)
        if sh is None:continue
        L,reason=pub.lineup_game(gid,es,b,sh,a.roster);amb={}
        if L is None and reason in ("incomplete_substitution_batch","not_five_active"):
            adj,amb,_,_=p.reconcile(es,b)
            if adj is not None:
                L,reason=pub.lineup_game(gid,adj,b,sh,a.roster)
                if L is not None:es=adj
        if L is None:continue
        meta=game_meta(gid)
        if meta is None:failures["factual_metadata"]+=1;continue
        day,teams,venue,tot=meta
        checks=p.consumer(gid,es,b,L,amb)
        for m in events:
            if checks[m]!="pass":failures[m+":"+checks[m]]+=1;continue
            rows=rim_defense_data.replay(pub,es,b,L,IDS,disruption=m=="disruption",boards=True if m=="oreb" else "defensive" if m=="dreb" else False)
            assert not isinstance(rows,str)
            events[m].extend([[day,int(gid),*r] for r in rows])
            counts[m]+=1
        if checks["possession"]=="pass":
            # Possession model ALSO uses rebound opportunities in the prior.
            # Require both rebounding event types to be unambiguous, rather
            # than silently pass a canonical but uncertain rebound count.
            if set(amb)&{"oreb","dreb"}:
                failures["possession:ambiguous_prior_boards"]+=1;continue
            try:replay=battle_data.replay(pub,es,b,L,teams,IDS,tot)
            except (ValueError,KeyError,AssertionError) as e:failures["possession:"+type(e).__name__]+=1;continue
            battle.append((day,gid,teams,venue,tot,*replay))
            for pid,v in L.items():
                k=pid+":"+str(v["teamId"])
                if k not in IDS or not v["boxMinutes"]:continue
                on=v["stats"]["on"]
                decisions.append([day,IDS[k],v["boxMinutes"],*[on[s]["oreb"]+on[s]["dreb"] for s in ("off","def")]])
            counts["possession"]+=1
        else:failures["possession:"+checks["possession"]]+=1
    return events,battle,decisions,counts,failures

def score_defense(events):
    models={"rim":rim_defense_v01,"disruption":disruption_v01,"oreb":offensive_rebounding_v01,"dreb":defensive_rebounding_v01}
    result={}
    for m,model in models.items():
        # Exact production historical calibration, once per metric.
        fit=model.fit(model.load(OLD))
        base=model.load(a.ROOT)
        assert list(base[0])==KEYS
        old=model.score(base,fit,DAY)
        arr=np.asarray(events[m],dtype=np.int64)
        if len(arr):
            assert arr.shape[1]==base[3].shape[1]
            merged=np.concatenate((base[3],arr),axis=0)
        else:merged=base[3].copy()
        # Keep all box-only priors and the original grade mapping unchanged.
        updated=(*base[:3],merged,base[4])
        new=model.score(updated,fit,DAY)
        assert [r["key"] for r in old]==[r["key"] for r in new]==KEYS
        result[m]=report([r["grade"] for r in old],[r["grade"] for r in new],np.array([r["minutes"] for r in old]))
        result[m].update(baseEvents=len(base[3]),newEvents=len(arr))
        print("FROZEN_METRIC="+json.dumps({"metric":m,**result[m]},sort_keys=True),flush=True)
    return result
def context(root,stamp,pin):
    script=Path(possession_model.__file__).with_name("possession_context.cjs")
    raw=subprocess.check_output(["node",str(script),str(SYN),str(root/"data/roster_2027_advanced.json"),str(stamp)+"="+pin])
    ctx=json.loads(raw)
    n=len(json.loads((root/"data/roster_2027_advanced.json").read_text())["players"])
    assert len(ctx[str(stamp)])>=.75*n
    return ctx
def make_model(root,prior,ctx):
    keys,logs,games=battle_data.load(root)
    hist=possession_model.historical(root/"data/current_player_season_stats.csv",keys)
    boards=possession_model.boards(root,keys,games)
    return keys,logs,games,hist,boards,possession_model.Model(keys,logs,games,hist,boards,prior,ctx)
def score_possession(extra,extra_decisions):
    prior=possession_history.fit(possession_history.source(HISTORY))
    ctx_ref=context(REF,20261207,"cd146cfaa274c3e3bba2c4c3067eae1fa1b21dff")
    *_,reference=make_model(REF,prior,ctx_ref)
    scale=possession_release.anchor(reference)
    ctx=context(a.ROOT,DAY,"d74ce4b9e0ddf3f279ceaf277e5fb45b8d89fa59")
    keys,logs,games,hist,boards,base=make_model(a.ROOT,prior,ctx)
    assert list(keys)==KEYS
    assert not ({g[1] for g in games}&{g[1] for g in extra})
    x=np.asarray(extra_decisions,float)
    updated_boards=np.concatenate((boards,x),axis=0) if len(x) else boards
    candidate=possession_model.Model(keys,logs,sorted([*games,*extra]),hist,updated_boards,prior,ctx)
    old,og=possession_release.score(base,DAY,scale)
    new,ng=possession_release.score(candidate,DAY,scale)
    res=report(og,ng,base.minutes)
    res.update(baseGames=len(games),addedGames=len(extra),basePlayersWithExposure=int((base.exposure>0).sum()),candidatePlayersWithExposure=int((candidate.exposure>0).sum()))
    print("FROZEN_METRIC="+json.dumps({"metric":"possession",**res},sort_keys=True),flush=True)
    return res
def main():
    events,battle,decisions,counts,failures=collect()
    print("FROZEN_CANDIDATE_COUNTS="+json.dumps(dict(counts),sort_keys=True),flush=True)
    a.OUT.mkdir(parents=True,exist_ok=True)
    summary=dict(candidateGames=dict(counts),failures=dict(failures),scope="Core frozen-model sensitivity; raw defensive grades before the existing opportunity adjustment, not a full production grade replay. No live-summary probe or loosened tolerance accepted. Uses canonical 5595 roster; phase2 used 5587. Possession additionally requires unambiguous rebound counts for its prior.")
    for name,func in [("defense",lambda:score_defense(events)),("possession",lambda:score_possession(battle,decisions))]:
        try:summary[name]=func()
        except Exception as e:
            import traceback
            traceback.print_exc()
            summary[name+"Error"]=type(e).__name__+":"+str(e)
        (a.OUT/"phase3-summary.json").write_text(json.dumps(summary,indent=2))
    print("PBP_PHASE3_SUMMARY="+json.dumps(summary,sort_keys=True),flush=True)
    assert "defense" in summary and "possession" in summary,"Incomplete comparison; inspect partial results"
if __name__=="__main__":main()
