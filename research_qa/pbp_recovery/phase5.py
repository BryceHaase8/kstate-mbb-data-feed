#!/usr/bin/env python3
"""Position no-regression gate on actual pinned data, then all-input grade replay."""
import phase4 as v4
import phase3 as q
import audit as a
from collections import Counter, defaultdict
from pathlib import Path
import json, os, subprocess, tempfile
from position_guard import retain

def load_pos(root):
    d=root/"public/portal_positions_2027"
    shards=[json.loads(p.read_text()) for p in sorted(d.glob("positions_*.json"))]
    assert len(shards)==128
    return d,shards,{pid:r for s in shards for pid,r in s["players"].items()}

def fix_positions(work,candidate):
    base,_,old=load_pos(a.ROOT)
    dest,shards,expanded=load_pos(candidate)
    m=json.loads((dest/"manifest.json").read_text())
    accepted,held=retain(old,expanded,m["gamesVerified"])
    before=defaultdict(lambda:[0.,0.,0]);after=defaultdict(lambda:[0.,0.,0]);new_games=set();contributed=set()
    # Rebuild exact audit totals from independently validated game records.
    for f in sorted((work/"pos-cache").glob("*.json")):
        row=json.loads(f.read_text())
        original=a.cache/f.name
        prior=json.loads(original.read_text()) if original.exists() else {}
        new=prior.get("lineup") is None and row.get("lineup") is not None
        if new:new_games.add(f.stem)
        for pid,r in (row.get("lineup") or {}).items():
            t=sum(r["positions"]);b=r["boxMinutes"]
            v=after[pid];v[0]+=t;v[1]+=b;v[2]+=1
            if not new:
                v=before[pid];v[0]+=t;v[1]+=b;v[2]+=1
            elif pid not in held and pid in accepted and t>0:contributed.add(f.stem)
    details=[]
    for pid,reason in held.items():
        t,b,n=after[pid]
        ot,ob,on=before[pid]
        details.append(dict(playerId=pid,reason=reason,oldGames=int(on),newCandidateGames=int(n),oldPositionMinutes=round(ot,4),expandedPositionMinutes=round(t,4),expandedBoxMinutes=round(b,4),expandedExcess=round(t-b,4),aggregateLimit=round(max(2,.04*b),4),withheldMinutes=round(t-ot,4),aggregateLimitExceeded=t>b+max(2,.04*b)))
        assert accepted[pid]==old[pid]
    for s in shards:
        s["players"]={pid:r for pid,r in accepted.items() if int(pid)%128==s["shard"]}
        v4.write(dest/("positions_"+str(s["shard"]).zfill(3)+".json"),s)
    m["playersWithRoleTime"]=len(accepted)
    m["qa"]["positionPlayerExpansionsHeld"]=len(held)
    m["qa"]["newPositionGamesWithUsablePlayerMinutes"]=len(contributed)
    m["warnings"]="Estimated lineup role minutes, not tracking or staff positions. Per-player validated coverage can differ; previously valid aggregates retained where expanded totals fail validation."
    v4.write(dest/"manifest.json",m)
    assert contributed==new_games,"Recovered game with no usable added player minutes"
    return dict(heldPlayers=len(held),reasonCounts=dict(Counter(held.values())),details=details,rawPositionPlayersBefore=len(old),rawPositionPlayersAfter=len(accepted),recoveredGamesWithUsableMinutes=len(contributed),withheldPlayerMinutes=round(sum(x["withheldMinutes"] for x in details),3))

def tree_all(rosterfile,candidate):
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=tmp+"/index")
        v4.git("read-tree",v4.PIN,env=env)
        files=[(rosterfile,"data/roster_2027_advanced.json")]
        for kind in ("shots","onoff","positions"):
            folder=candidate/"public"/f"portal_{kind}_2027"
            files.extend((f,"public/"+folder.name+"/"+f.name) for f in sorted(folder.glob("*.json")))
        for f,rel in files:
            oid=v4.git("hash-object","-w",f,env=env)
            v4.git("update-index","--add","--cacheinfo","100644,"+oid+","+rel,env=env)
        return v4.git("write-tree",env=env)

def main():
    summary=dict(scope="Research shadow. No production files, staff positions or model formulas changed. Position-only recovery uses existing estimated role method.")
    def save():v4.write(a.OUT/"phase5-summary.json",summary)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        candidate,summary["publicShadow"]=v4.shadow(work)
        summary["positionGuard"]=fix_positions(work,candidate)
        js=Path(__file__).with_name("reader_audit.cjs")
        raw=subprocess.check_output(["node",str(js),str(v4.DEF/"pbp_extract.cjs"),str(a.ROOT),str(candidate),str(a.ROOT/"data/roster_2027_advanced.json")])
        summary["reader"]=json.loads(raw);save()
        print("POSITION_NO_REGRESSION="+json.dumps({"guard":summary["positionGuard"],"reader":summary["reader"]},sort_keys=True),flush=True)
        assert summary["reader"]["lostPositionPlayers"]==0,"Previously supported position profiles lost"
        assert summary["reader"]["legacyBaselineExact"]
        # Replay using expanded On/Off/Positions as actual inputs alongside
        # shots and defense arrays, rather than assuming they are unused.
        (candidate/"data").symlink_to(a.ROOT/"data",target_is_directory=True)
        (candidate/"public/portal_game_logs_2027").symlink_to(a.ROOT/"public/portal_game_logs_2027",target_is_directory=True)
        events,battle,decisions,counts,failures=q.collect()
        summary["candidateModelGames"]=dict(counts);save()
        prev=json.loads((v4.FEED/"grades.json").read_text())
        cores,opps=v4.core_models(events)
        roster=a.ROOT/"data/roster_2027_advanced.json"
        control=v4.grade_replay(work/"control",a.ROOT,v4.tree(roster),cores[0],opps[0],prev)
        summary["gradeControlVsPublished"]={s:v4.compare(v4.column(prev,s),v4.column(control,s)) for s in v4.SKILLS}
        save()
        assert all(v["changed"]==0 for v in summary["gradeControlVsPublished"].values())
        expanded=v4.grade_replay(work/"expanded",candidate,tree_all(roster,candidate),cores[1],opps[1],prev,work/"control")
        summary["gradeCandidateVsControl"]={s:v4.compare(v4.column(control,s),v4.column(expanded,s)) for s in v4.SKILLS}
        summary["gradePlayersChanged"]=sum(control["grades"][k]!=expanded["grades"][k] for k in q.KEYS)
        summary["possession"]=v4.possession_compare(battle,decisions)
        save()
        print("PBP_PHASE5_SUMMARY="+json.dumps(summary,sort_keys=True),flush=True)
        assert summary["possession"]["controlVsPublished"]["changed"]==0
        assert all(v["baselineAggregationMismatches"]==0 for v in summary["publicShadow"]["feeds"].values())
if __name__=="__main__":main()
