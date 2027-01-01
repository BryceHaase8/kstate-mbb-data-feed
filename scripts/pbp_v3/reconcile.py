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

