"""Research-only reconciliation of existing possession decision prior rows.
The factual player-game identity/date/minutes contract is authoritative.
Unsupported rows are held as whole observations, never rescaled or reassigned.
Do not alter official factual totals, historical fit, or full-game lineups.
"""
import collections,json,os
from pathlib import Path
import numpy as np
import pbp_daily_hooks as hooks
import pbp_recovery_stage as stage
from pbp_recovery_reader import metric_input
import possession_shadow as prior
import score_shadow as shadow

def reason(gid,key,date,minutes,official,game_ids,athlete_teams):
    target=official.get((gid,key))
    if target is None:
        if gid not in game_ids:return "official_game_missing"
        if athlete_teams.get((gid,key.split(":")[0])):return "official_team_identity_mismatch"
        return "official_player_missing"
    if target[0]!=date:return "official_date_mismatch"
    if target[1]<=0:return "official_nonpositive_minutes"
    if target[1]!=minutes:return "official_minutes_mismatch"
    return None

def reconcile(keys,decisions,records,official,raw_boxes,day):
    """records: (gameId,key,date,minutes,off,def,source).
    Match original numeric rows exactly as a multiset; remove only the rows
    independently identified as unsupported. Identical numeric rows are
    interchangeable in this prior, not treated as the same player-game.
    """
    ids={k:i for i,k in enumerate(keys)}
    assert len(ids)==len(keys)
    game_ids={g for g,k in official}
    athlete_teams=collections.defaultdict(set)
    for g,k in official:athlete_teams[(g,k.split(":")[0])].add(k.split(":")[1])
    original=collections.Counter(map(tuple,decisions.tolist()))
    checked=collections.Counter();drop=collections.Counter()
    used=set();counts=collections.Counter();affected=set()
    for gid,key,date,m,o,d,source in records:
        assert source in ("strict","recovered") and (gid,key) not in used
        assert key in ids and date<=day and m>0 and o>=0 and d>=0
        assert int(o)==o and int(d)==d
        used.add((gid,key))
        row=(date,ids[key],m,o,d);checked[row]+=1
        why=reason(gid,key,date,m,official,game_ids,athlete_teams)
        if why is None:continue
        drop[row]+=1;affected.add(key)
        counts[why]+=1;counts[source+"RowsHeld"]+=1
        counts["minutesHeld"]+=m;counts["offDecisionsHeld"]+=o;counts["defDecisionsHeld"]+=d
        pid,team=key.split(":")
        raw=raw_boxes.get(gid,{}).get(pid)
        if raw is None:counts["heldRawBoxPlayerMissing"]+=1
        elif str(raw["team"])!=team:counts["heldRawBoxTeamMismatch"]+=1
        elif float(raw["minutes"])!=m:counts["heldRawBoxMinutesMismatch"]+=1
        else:counts["heldRawBoxCorroboratesCache"]+=1
    assert checked==original,"Original decision evidence not exactly reconstructed"
    pending=drop.copy();keep=[]
    for row in decisions:
        k=tuple(row.tolist())
        if pending[k]:
            pending[k]-=1;keep.append(False)
        else:keep.append(True)
    assert not +pending
    fixed=decisions[np.asarray(keep,dtype=bool)]
    held=decisions[~np.asarray(keep,dtype=bool)]
    assert len(fixed)+len(held)==len(decisions)
    assert collections.Counter(map(tuple,fixed.tolist()))+drop==original
    assert np.allclose(fixed[:,2:].sum(0)+held[:,2:].sum(0),decisions[:,2:].sum(0),rtol=0,atol=1e-7)
    return fixed,dict(originalRows=len(decisions),acceptedRows=len(fixed),heldRows=len(held),
        affectedPlayers=len(affected),classification=dict(counts),
        factualRowsChanged=0,fullGameDesignChanged=False)

def reconstruct(root,keys,games):
    ids=set(keys)
    strict,extra=hooks._boards
    strict_ids={str(g[1]) for g in strict}
    _,sidecars=hooks.evidence()
    side={str(r["gameId"]):r for r in sidecars}
    rows=[]
    def add(date,gid,L,source):
        for pid,v in L.items():
            k=pid+":"+str(v["teamId"])
            if k not in ids or not v["boxMinutes"]:continue
            on=v["stats"]["on"]
            rows.append((gid,k,date,float(v["boxMinutes"]),
                *[on[s]["oreb"]+on[s]["dreb"] for s in ("off","def")],source))
    for date,gid,*_ in strict:
        gid=str(gid)
        add(date,gid,stage.read(root/"data/advanced_2027_verified_games"/(gid+".json"))["lineup"],"strict")
    for date,gid,*_ in games:
        gid=str(gid)
        if gid in strict_ids:continue
        es,box,L=metric_input(side[gid],"possession")
        add(date,gid,L,"recovered")
    return rows

def same_design(a,b):
    assert a.games is b.games and a.ctx is b.ctx
    assert np.array_equal(a.y,b.y) and np.array_equal(a.w,b.w)
    assert np.array_equal(a.idx,b.idx) and np.array_equal(a.target,b.target)
    assert (a.X!=b.X).nnz==0 and (a.T!=b.T).nnz==0

def run(b,root,out):
    import possession_release as release
    from possession_model import aggregate
    control=stage.read(out/"possession.json")
    published=stage.read(Path(os.environ["V3_PUBLISHED_POSSESSION"]))
    assert control==published
    reportfile=Path(os.environ["V3_RESULT"]);report=stage.read(reportfile)
    assert report["publishedControlExact"] and report["changed"]["changed"]==502
    assert report["addedDecisionPlayerGames"]==2446
    roster=stage.read(root/"data/roster_2027_advanced.json")
    keys,logs,hist,decisions,fit=b.args
    day=int(control["through"].replace("-",""))
    current=aggregate(logs,len(keys),day)[:,0]
    official=prior.official_records(root,roster["teams"])
    current_check=np.zeros(len(keys));idx={k:i for i,k in enumerate(keys)}
    for (_,k),(date,m) in official.items():
        if k in idx and date<=day and m>0:current_check[idx[k]]+=m
    assert np.allclose(current_check,current,rtol=0,atol=1e-7)
    fixed,audit=reconcile(keys,decisions,reconstruct(root,keys,b.games),official,
        hooks.pub.load_box(root/"data/advanced_2027_player_box.csv.gz"),day)
    base_minutes=aggregate(decisions,len(keys),day)[:,0]
    fixed_minutes=aggregate(fixed,len(keys),day)[:,0]
    assert int((base_minutes>current+1e-7).sum())==1
    assert np.all(fixed_minutes<=current+1e-7),"Unresolved legacy overage"
    assert np.all(fixed_minutes<=base_minutes+1e-7)
    newrows=stage.read(Path(os.environ["V3_EXACT_DECISIONS"]))["rows"]
    corrected=prior.augment(keys,b.games,fixed,newrows,official,day)
    corrected,guard=prior.guard_minutes(keys,fixed,corrected,current,day)
    assert guard["baselineOverCapPlayers"]==guard["proposedOverCapPlayers"]==0
    assert guard["acceptedDecisionPlayerGames"]==2446
    assert np.array_equal(corrected[len(fixed):,2:].sum(0),[45453,40056,39997])
    fixed_model=type(b)(keys,logs,b.games,hist,fixed,fit,b.ctx)
    candidate=type(b)(keys,logs,b.games,hist,corrected,fit,b.ctx)
    same_design(b,fixed_model);same_design(b,candidate)
    scale=stage.read(out.parent/"possession_scale.json")["scale"]
    _,g0=release.score(fixed_model,day,scale)
    _,g1=release.score(candidate,day,scale)
    corrected_base=dict(zip(keys,g0.tolist()));corrected_v3=dict(zip(keys,g1.tolist()))
    candidatefile=Path(os.environ["V3_CANDIDATE_POSSESSION"])
    previous=stage.read(candidatefile)
    original_v3=previous["possessionBattle"]
    team=shadow.kstate_team(roster)
    audit.update(baselineOverCapPlayersBefore=1,baselineOverCapPlayersAfter=0,
        acceptedNewRecords=2446,fullGameDesignExact=True,
        correctedV2VsPublished=shadow.summary(control["possessionBattle"],corrected_base,keys,team),
        correctedV3VsPublished=shadow.summary(control["possessionBattle"],corrected_v3,keys,team),
        correctedV3VsOriginalV3=shadow.summary(original_v3,corrected_v3,keys,team),
        correctedV3VsCorrectedV2=shadow.summary(corrected_base,corrected_v3,keys,team))
    Path(os.environ["V3_UNCORRECTED_POSSESSION"]).write_text(json.dumps(previous,separators=(",",":")))
    candidatefile.write_text(json.dumps(dict(previous,possessionBattle=corrected_v3),separators=(",",":")))
    report["legacyReconciliation"]=audit
    reportfile.write_text(json.dumps(report,indent=2,sort_keys=True))
    print("PBP_V3_LEGACY_RECONCILIATION="+json.dumps(audit,sort_keys=True),flush=True)
