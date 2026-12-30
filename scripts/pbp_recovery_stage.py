#!/usr/bin/env python3
"""Stage V2 PBP data alongside immutable strict output. Never publish in place.

Input is a completed strict factual/advanced snapshot. Output must be a new
directory. Per-game candidate replay evidence is separate from legacy cache.
"""
import argparse, gzip, hashlib, json, os, shutil, tempfile
from collections import Counter, defaultdict
from pathlib import Path
import publish_2027_advanced as pub
import pbp_recovery_core as core
from pbp_position_guard import retain

POLICY="pbp-recovery-v2.0"
EVENT_FIELDS={"shot","ft","oreb","dreb","tov","stl","blk","pf"}
FIELDS=["season","gameId","date","team","opponent","homeAway","teamScore","opponentScore","started","minutes","pts","reb","ast","stl","blk","tov","pf","fgm","fga","threePm","threePa","ftm","fta","oreb","dreb"]

def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def roster_map(doc):
    out={str(p[0]):p for p in doc["players"]}
    require(len(out)==len(doc["players"]),"Ambiguous roster identities")
    return out
def factual(root,teams):
    base=root/"public/portal_game_logs_2027"
    m=read(base/"manifest.json");cov=read(base/"coverage.json")
    require(m["season"]==cov["season"]==2027 and m["modulo"]==128,"Factual season/schema")
    require(cov["status"]=="COMPLETE" and cov["verifiedCompletedGames"]==m["gamesVerified"] and not any(cov.get(k) for k in ("missingGameIds","scoreMismatchGameIds","sourceErrors","duplicateSourceGameIds","sourceDisappearedDates")),"Hold: factual coverage incomplete")
    names={name:str(t) for t,name in teams.items()}
    require(len(names)==len(teams),"Duplicate team labels")
    logs=defaultdict(dict)
    for i in range(128):
        s=read(base/f"games_{i:03}.json")
        require(s["season"]==2027 and s["shard"]==i and s["fields"]==FIELDS,"Factual shard schema")
        for p,rows in s["players"].items():
            require(p.isdigit() and int(p)%128==i,"Factual shard identity")
            for r in rows:
                require(len(r)==len(FIELDS) and r[0]==2027 and r[2]<=m["latestGameDate"],"Factual row date/schema")
                t=names.get(r[3])
                if t is None:continue
                gid=str(r[1]);k=(p,t)
                require(k not in logs[gid],"Duplicate factual athlete/game/team")
                logs[gid][k]=r
    return logs,m["latestGameDate"]

def normalize_shots(gid,shot,box):
    out={}
    for pid,rows in shot.items():
        out[pid]=[]
        for raw in rows:
            r=list(raw)
            require(r[0]==gid and r[1]==box[pid]["team"] and r[3] in (2,3) and r[4] in (0,1),"Recovered shot contract")
            if not r[4]:r[7]=None
            if r[7] is not None and (r[7]==pid or r[7] not in box or box[r[7]]["team"]!=r[1]):return None
            if (r[3]==2)!=(r[8] in ("Rim","Short Paint","Midrange")):return None
            out[pid].append(r)
    return out

def clock_check(L,es):
    dur=40+max(0,max(int(e["period_number"]) for e in es)-2)*5
    teams={r["teamId"] for r in L.values()}
    require(len(teams)==2,"Clock teams")
    for t in teams:
        rr=[v for v in L.values() if v["teamId"]==t]
        require(abs(sum(v["stats"]["on"]["minutes"] for v in rr)-5*dur)<.005,"Clock conservation")
        for i in range(5):require(abs(sum(v["positions"][i] for v in rr)-dur)<.005,"Role clock conservation")
        for v in rr:require(abs(sum(v["positions"])-v["stats"]["on"]["minutes"])<.001,"Player clock conservation")

def recover(gid,raw,box,old,roster,roles,logs):
    if old.get("lineup") is not None:return None,"strict_lineup_exists"
    if len(raw)<50:return None,"pbp_too_short"
    if any(pub.elapsed(e) is None for e in raw):return None,"bad_clock"
    es,b,fix=core.prepare(gid,raw,box,roster,logs)
    shot,sr=core.shot_candidate(gid,es,b,old,box,fix)
    if shot is None:return None,"shot:"+str(sr)
    if old.get("shots") is None:
        shot=normalize_shots(gid,shot,b)
        if shot is None:return None,"shot_contract"
    else:shot=old["shots"]
    L,why=pub.lineup_game(gid,es,b,shot,roles);amb={};moved=0
    if L is None and why in ("incomplete_substitution_batch","not_five_active"):
        adj,amb,moved,_=core.reconcile(es,b)
        if adj is not None:
            L,why=pub.lineup_game(gid,adj,b,shot,roles)
            if L is not None:es=adj
    if L is None and old.get("shots") is not None:return None,str(why)
    if L is not None:
        clock_check(L,es)
        require(set(amb)<=EVENT_FIELDS,"Unknown ambiguity")
    # Candidate replay may have ambiguous event attribution. Never place
    # its provisional statistical payload into the legacy verified cache.
    return dict(shots=shot,lineup=L if L is not None and not amb else None,
                positions=L is not None,ambiguity=amb if L is not None else {},
                corrections=fix,movedEvents=moved,
                replay=dict(events=es,box=b,provisionalLineup=L) if L is not None else None),None

def cache(gid,shot,L):
    return dict(schemaVersion=1,season=2027,gameId=gid,shots=shot,lineup=L,qa=dict(shotsVerified=shot is not None,lineupVerified=L is not None))
def public_rows(root,kind):
    src=root/"public"/f"portal_{kind}_2027"
    m=read(src/"manifest.json")
    docs=[read(src/f"{kind}_{i:03}.json") for i in range(128)]
    require(m["season"]==2027 and m["modulo"]==128,"Advanced manifest schema")
    rows={}
    for i,d in enumerate(docs):
        require(d["season"]==2027 and d["schemaVersion"]==1 and d["shard"]==i and d["modulo"]==128,"Advanced shard schema")
        for p,r in d["players"].items():
            require(p.isdigit() and int(p)%128==i and p not in rows,"Advanced shard identity")
            rows[p]=r
    return src,m,docs,rows

def build(root,out,canonical):
    root=root.resolve();out=out.resolve()
    require(out!=root and root not in out.parents and not out.exists(),"Output must be a new directory outside input")
    data=root/"data";original=data/"advanced_2027_verified_games";source=data/"advanced_2027_pbp/games"
    rolesdoc=read(data/"roster_2027_advanced.json");roles=roster_map(rolesdoc);roster=roster_map(read(canonical))
    require(rolesdoc["teams"]==read(canonical)["teams"],"Canonical team identity mismatch")
    logs,through=factual(root,rolesdoc["teams"]);boxes=pub.load_box(data/"advanced_2027_player_box.csv.gz")
    before=pub.consolidate(original,roles)
    require(before[3]>0 and before[4]>0,"No strict baseline")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix="pbp-stage-") as temp:
        scratch=Path(temp);full=scratch/"full";pos=scratch/"pos";dest=scratch/"result"
        full.mkdir();pos.mkdir();dest.mkdir()
        for f in sorted(original.glob("*.json")):
            os.link(f,full/f.name);os.link(f,pos/f.name)
        records=dest/"data/advanced_2027_recovery_v2";records.mkdir(parents=True)
        counts=Counter();reject=Counter();newpos=set()
        for f in sorted(source.glob("*.csv.gz")):
            gid=f.name[:-7];target=original/(gid+".json")
            old=read(target) if target.exists() else {}
            if old.get("lineup") is not None:continue
            if gid not in boxes:reject["missing_box"]+=1;continue
            raw=pub.read_csv(f)
            r,why=recover(gid,raw,boxes[gid],old,roster,roles,logs)
            if r is None:reject[why]+=1;continue
            shot=r.pop("shots");L=r.pop("lineup")
            if old.get("shots") is None:counts["shots"]+=1
            if r["positions"]:counts["positions"]+=1;newpos.add(gid)
            if L is not None:counts["onoff"]+=1
            pub.save_json(full/(gid+".json"),cache(gid,shot,L))
            pub.save_json(pos/(gid+".json"),cache(gid,shot,r["replay"]["provisionalLineup"] if r["positions"] else None))
            # Only candidate records; never expose as legacy verified-game schema.
            record=dict(schemaVersion=2,policy=POLICY,season=2027,gameId=gid,rawSha256=sha(f),originalBoxSha256=digest(boxes[gid]),strictCacheSha256=sha(target) if target.exists() else None,shots=shot if old.get("shots") is None else None,fullLineup=L,**r)
            payload=json.dumps(record,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
            (records/(gid+".json.gz")).write_bytes(gzip.compress(payload,mtime=0))
        shots,onoff,_,ns,nl=pub.consolidate(full,roles);_,_,positions,_,np=pub.consolidate(pos,roles)
        require((ns,nl,np)==(before[3]+counts["shots"],before[4]+counts["onoff"],before[4]+counts["positions"]),"Recovered count conservation")
        result={}
        for i,(kind,players,n) in enumerate((("shots",shots,ns),("onoff",onoff,nl),("positions",positions,np))):
            src,m,docs,old=public_rows(root,kind)
            require(old==before[i],"Strict baseline aggregate mismatch: "+kind)
            held={}
            if kind=="positions":players,held=retain(old,players,np)
            elif kind=="shots":
                prior_games={r[0] for rows in old.values() for r in rows}
                for pid,rows in old.items():require([r for r in players.get(pid,[]) if r[0] in prior_games]==rows,"Existing shots changed")
            else:
                for pid,r in old.items():require(pid in players and players[pid]["games"]>=r["games"],"Existing On/Off coverage lost")
            if kind=="positions":
                contributed=set()
                for gid in newpos:
                    d=read(pos/(gid+".json"))
                    if any(pid in players and pid not in held and sum(v["positions"])>0 for pid,v in d["lineup"].items()):contributed.add(gid)
                require(contributed==newpos,"Position game has no usable added minutes")
            dst=dest/"public"/src.name
            buckets=defaultdict(dict)
            for pid,row in players.items():buckets[int(pid)%128][pid]=row
            for i,d in enumerate(docs):
                d["players"]=buckets[i]
                pub.save_json(dst/f"{kind}_{i:03}.json",d)
            m["gamesVerified"]=n;m["qa"].update(verifiedShotGames=ns,verifiedFivePlayerGames=nl,verifiedPositionGames=np)
            m[{"shots":"playersWithShots","onoff":"playersWithVerifiedGameSplits","positions":"playersWithRoleTime"}[kind]]=len(players)
            if kind=="positions":
                m["coveragePolicy"]="independent_position_minutes_v2"
                m["method"]="Verified five-player clock intervals; position minutes independent of event attribution"
                m["qa"]["positionPlayerExpansionsHeld"]=len(held)
                m["qa"]["newPositionGamesWithUsablePlayerMinutes"]=len(contributed)
                m["warnings"]="Estimated lineup role minutes, not tracking or staff positions. Per-player coverage may differ; valid original aggregates retained where expanded totals fail validation."
            pub.save_json(dst/"manifest.json",m)
            result[kind]=dict(games=n,players=len(players),held=len(held),heldReasons=dict(Counter(held.values())))
        # Exact legacy verified cache values survive independently of overlays.
        for f in original.glob("*.json"):
            o=read(f);x=read(full/f.name);y=read(pos/f.name)
            if o.get("shots") is not None:require(x["shots"]==y["shots"]==o["shots"],"Strict shot cache changed")
            if o.get("lineup") is not None:require(x["lineup"]==y["lineup"]==o["lineup"],"Strict lineup cache changed")
        summary=dict(policy=POLICY,through=through,sourceGames=len(list(source.glob("*.csv.gz"))),added=dict(counts),rejected=dict(reject),feeds=result,sidecarGames=len(list(records.glob("*.json.gz"))),boxFileSha256=sha(data/"advanced_2027_player_box.csv.gz"),rosterSha256=sha(canonical),strictCachesPreserved=True)
        pub.save_json(dest/"summary.json",summary)
        dest.rename(out)
    return summary

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--canonical-roster",type=Path,required=True)
    x=parser.parse_args()
    print("PBP_STAGED="+json.dumps(build(x.root,x.out,x.canonical_roster),sort_keys=True),flush=True)
