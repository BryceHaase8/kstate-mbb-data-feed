"""Research-only possession decision prior augmentation.
Only fully identified player-game decision exposures enter the prior.
No additional lineup-game design rows and no scoring allocation changes.
"""
import argparse,collections,json,os,sys
from pathlib import Path
import numpy as np
import possession_audit as audit
import score_shadow as shadow
import pbp_recovery_stage as stage

def collect_file(root,roster,model,battle_model,out):
    keys=[str(p[0])+":"+str(p[2]) for p in stage.read(roster)["players"]]
    rows=[]
    def collect(gid,exact,logs):
        dates={r[2] for r in logs.values()};assert len(dates)==1
        day=int(next(iter(dates)).replace("-",""))
        for i,(m,o,d) in sorted(exact.items()):rows.append([str(gid),day,keys[i],m,o,d])
    result=audit.run(root,roster,model,battle_model,collect)
    assert result["audit"]["endpoint_replay_games"]==118 and len(rows)==2446
    assert len({(r[0],r[2]) for r in rows})==len(rows)
    assert sum(r[3] for r in rows)==45453
    assert sum(r[4] for r in rows)==40056 and sum(r[5] for r in rows)==39997
    assert len({r[2] for r in rows})==1898 and len({r[0] for r in rows})==118
    out.write_text(json.dumps(dict(through=result["through"],rows=rows),separators=(",",":")))

def augment(keys,games,decisions,records,official,day):
    ids={k:i for i,k in enumerate(keys)};assert len(ids)==len(keys)
    existing={str(g[1]) for g in games}
    used=set();extra=[]
    for gid,date,key,m,o,d in records:
        assert gid not in existing and (gid,key) not in used and key in ids
        assert date<=day and m>0 and o>=0 and d>=0 and int(o)==o and int(d)==d
        assert official.get((gid,key))==(date,m),("Official identity/minutes mismatch",gid,key)
        used.add((gid,key));extra.append([date,ids[key],m,o,d])
    a=np.asarray(extra,dtype=decisions.dtype)
    assert a.ndim==2 and a.shape[1]==decisions.shape[1]==5
    result=np.concatenate((decisions,a))
    assert np.array_equal(result[:len(decisions)],decisions)
    return result

def guard_minutes(keys,baseline,expanded,current,day):
    """Preserve the exact published baseline; never increase legacy overages.
    Reject all new rows for a player if the entire proposed addition cannot
    fit within official current minutes. No fractional or arbitrary selection.
    """
    n=len(keys);tol=1e-7
    assert np.array_equal(expanded[:len(baseline)],baseline)
    assert current.shape==(n,) and np.isfinite(current).all() and np.all(current>=0)
    def minutes(rows):
        a=rows[rows[:,0]<=day]
        assert np.all(a[:,1]>=0) and np.all(a[:,1]<n) and np.all(a[:,1]==a[:,1].astype(int))
        assert np.all(a[:,2]>=0) and np.isfinite(a[:,2]).all()
        return np.bincount(a[:,1].astype(int),weights=a[:,2],minlength=n)
    old=minutes(baseline);proposed=minutes(expanded)
    bad=old>current+tol
    overflow=proposed>current+tol
    extra=expanded[len(baseline):]
    keep=~overflow[extra[:,1].astype(int)]
    retained=extra[keep];held=extra[~keep]
    result=np.concatenate((baseline,retained))
    after=minutes(result)
    assert np.array_equal(result[:len(baseline)],baseline)
    assert np.all(after<=np.maximum(old,current)+tol)
    assert np.all(np.abs(after[bad]-old[bad])<=tol)
    assert np.all(after[~bad]<=current[~bad]+tol)
    assert np.array_equal(retained[:,2:].sum(0)+held[:,2:].sum(0),extra[:,2:].sum(0))
    assert len(retained)>0,"All candidate records held"
    return result,dict(
        baselineOverCapPlayers=int(bad.sum()),
        baselineMaxOverCapMinutes=float(np.maximum(old-current,0).max()),
        proposedOverCapPlayers=int(overflow.sum()),
        candidatePlayersHeld=len(set(held[:,1].astype(int))),
        heldDecisionPlayerGames=len(held),
        heldMinutes=float(held[:,2].sum()),
        heldOffDecisions=int(held[:,3].sum()),
        heldDefDecisions=int(held[:,4].sum()),
        acceptedDecisionPlayerGames=len(retained),
        acceptedPlayers=len(set(retained[:,1].astype(int))),
        acceptedMinutes=float(retained[:,2].sum()),
        acceptedOffDecisions=int(retained[:,3].sum()),
        acceptedDefDecisions=int(retained[:,4].sum()),
        legacyOveragesNotIncreased=True)

def official_records(root,teams):
    names={v:str(k) for k,v in teams.items()};out={}
    for p in sorted((root/"public/portal_game_logs_2027").glob("games_*.json")):
        for i,rows in stage.read(p)["players"].items():
            for r in rows:
                t=names.get(r[3])
                if not t:continue
                k=(str(r[1]),str(i)+":"+t)
                assert k not in out
                out[k]=(int(r[2].replace("-","")),float(r[9]))
    return out

def legacy_minutes(root,keys,games,decisions,official,current,day):
    """Locate stale cached vs official minutes by game and identity.
    Reconstruct the production board rows exactly before diagnosing them.
    No player identities or private per-game rows leave scratch.
    """
    import pbp_daily_hooks as hooks
    ids={k:i for i,k in enumerate(keys)}
    strict,extra=hooks._boards
    strict_ids={str(g[1]) for g in strict}
    _,records=hooks.evidence()
    side={str(r["gameId"]):r for r in records}
    actual=[]
    comparisons=[]
    def add(date,gid,L):
        for pid,v in L.items():
            k=pid+":"+str(v["teamId"])
            if k not in ids or not v["boxMinutes"]:continue
            on=v["stats"]["on"]
            m=float(v["boxMinutes"])
            actual.append([date,ids[k],m,*[on[s]["oreb"]+on[s]["dreb"] for s in ("off","def")]])
            target=official.get((gid,k))
            comparisons.append((ids[k],date,m,target,gid in strict_ids))
    for date,gid,*_ in strict:
        gid=str(gid)
        add(date,gid,stage.read(root/"data/advanced_2027_verified_games"/(gid+".json"))["lineup"])
    for date,gid,*_ in games:
        if str(gid) in strict_ids:continue
        from pbp_recovery_reader import metric_input
        rec=side[str(gid)]
        es,box,L=metric_input(rec,"possession")
        add(date,str(gid),L)
    # Extra games may have a different stable order than final sorted games.
    # Compare multisets rather than infer row identities from date/player.
    assert sorted(map(tuple,actual))==sorted(map(tuple,decisions.tolist()))
    obs=np.zeros(len(keys))
    for i,date,m,target,_ in comparisons:
        if date<=day:obs[i]+=m
    bad=set(np.flatnonzero(obs>current+1e-7))
    assert len(bad)==1 and np.isclose(max(obs-current),1)
    report=collections.Counter()
    for i,date,m,target,strict_source in comparisons:
        if i not in bad or date>day:continue
        if target is None or target[0]!=date:
            report["missingOrMismatchedOfficialGame"]+=1
        elif target[1]!=m:
            report["differentMinuteRecords"]+=1
            report["strictCacheDifferences" if strict_source else "recoveryDifferences"]+=1
            report["netCachedMinusOfficialMinutes"]+=m-target[1]
            report["absoluteMinuteDifference"]+=abs(m-target[1])
    return dict(affectedPlayers=len(bad),legacyOverageMinutes=float(max(obs-current)),details=dict(report),
                correctionApplied=False,baselinePreserved=True)

def compare(b,root,out):
    # Called only after the exact live V2 release was replayed in scratch.
    import possession_release as release
    from possession_model import aggregate
    control=stage.read(out/"possession.json")
    published=stage.read(Path(os.environ["V3_PUBLISHED_POSSESSION"]))
    assert control==published,"Published Possession Battle control mismatch"
    extra=stage.read(Path(os.environ["V3_EXACT_DECISIONS"]))
    assert extra["through"]==control["through"]=="2026-12-30"
    day=int(control["through"].replace("-",""))
    keys,logs,hist,decisions,fit=b.args
    roster=stage.read(root/"data/roster_2027_advanced.json")
    assert keys==[str(p[0])+":"+str(p[2]) for p in roster["players"]]
    assert len(extra["rows"])==2446
    merged=augment(keys,b.games,decisions,extra["rows"],official_records(root,roster["teams"]),day)
    assert len(merged)-len(decisions)==2446
    assert np.array_equal(merged[:len(decisions)],decisions)
    delta=merged[len(decisions):,2:].sum(0)
    assert np.array_equal(delta,[45453,40056,39997])
    # Rebound exposure is a subset of current official minutes, not new time.
    current=aggregate(logs,len(keys),day)
    merged,minute_audit=guard_minutes(keys,decisions,merged,current[:,0],day)
    print("V3_POSSESSION_MINUTE_GUARD="+json.dumps(minute_audit,sort_keys=True),flush=True)
    c=type(b)(keys,logs,b.games,hist,merged,fit,b.ctx)
    assert c.games is b.games and c.ctx is b.ctx
    assert np.array_equal(c.y,b.y) and np.array_equal(c.w,b.w) and np.array_equal(c.idx,b.idx)
    assert np.array_equal(c.target,b.target) and (c.X!=b.X).nnz==0 and (c.T!=b.T).nnz==0
    scale=stage.read(out.parent/"possession_scale.json")["scale"]
    _,g=release.score(c,day,scale)
    old=control["possessionBattle"]
    new=dict(zip(keys,g.tolist()))
    result=dict(through=control["through"],publishedControlExact=True,
                baselineLineupGames=len(b.games),candidateLineupGames=len(c.games),
                proposedDecisionPlayerGames=2446,proposedPlayers=1898,proposedMinutes=45453,
                minuteGuard=minute_audit,
                addedDecisionPlayerGames=minute_audit["acceptedDecisionPlayerGames"],
                addedPlayers=minute_audit["acceptedPlayers"],
                addedMinutes=minute_audit["acceptedMinutes"],
                addedOffDecisions=minute_audit["acceptedOffDecisions"],
                addedDefDecisions=minute_audit["acceptedDefDecisions"],
                changed=shadow.summary(old,new,keys,shadow.kstate_team(roster)),
                lineupDesignExact=True,productionWrites=False)
    Path(os.environ["V3_RESULT"]).write_text(json.dumps(result,indent=2,sort_keys=True))
    if os.environ.get("V3_CANDIDATE_POSSESSION"):
        Path(os.environ["V3_CANDIDATE_POSSESSION"]).write_text(json.dumps(dict(control,possessionBattle=new),separators=(",",":")))
        result["legacyMinuteDiagnostic"]=legacy_minutes(root,keys,b.games,decisions,official_records(root,roster["teams"]),current[:,0],day)
        Path(os.environ["V3_RESULT"]).write_text(json.dumps(result,indent=2,sort_keys=True))
    print("PBP_V3_POSSESSION_SCORE="+json.dumps(result,sort_keys=True),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","roster","model","battle-model","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();collect_file(a.root,a.roster,a.model,a.battle_model,a.out)
