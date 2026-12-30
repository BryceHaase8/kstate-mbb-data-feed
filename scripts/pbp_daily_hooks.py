"""Candidate adapters for pinned daily entry points. Shadow only until release.
Historical fitting, strict game cache and model mathematics stay unchanged.
"""
import os,json,subprocess,tempfile,shutil,importlib
from pathlib import Path
from collections import Counter
from functools import lru_cache
import numpy as np
import pbp_recovery_stage as stage
from pbp_recovery_reader import read_game,metric_input
import publish_2027_advanced as pub

def candidate_root():
    return Path(os.environ["PBP_RECOVERY_STAGE"]).resolve()
def source_root():
    return Path(os.environ["PBP_RECOVERY_SOURCE"]).resolve()
def active(root):
    return str(Path(root).resolve())==os.environ.get("PBP_RECOVERY_NEW_ROOT")
def attach(root,repo,rev,rosterfile):
    # Only the matched current snapshot, never historical calibration.
    root=Path(root).resolve();candidate=candidate_root()
    if rev!=os.environ["PBP_RECOVERY_ESPN"]:raise ValueError("Recovery revision mismatch")
    if stage.digest(stage.read(Path(rosterfile)))!=stage.digest(stage.read(Path(os.environ["PBP_RECOVERY_ROSTER"]))):
        raise ValueError("Recovery roster mismatch")
    os.environ["PBP_RECOVERY_NEW_ROOT"]=str(root)
    for k in ("shots","onoff","positions"):
        src=candidate/"public"/f"portal_{k}_2027"
        dest=root/"public"/src.name
        shutil.copytree(src,dest,dirs_exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        env=dict(os.environ,GIT_INDEX_FILE=d+"/idx")
        def git(*args):return subprocess.check_output(["git","-C",str(repo),*args],env=env).decode().strip()
        git("read-tree",rev)
        files=[(Path(rosterfile),"data/roster_2027_advanced.json")]
        for k in ("shots","onoff","positions"):
            folder=candidate/"public"/f"portal_{k}_2027"
            files.extend((f,"public/"+folder.name+"/"+f.name) for f in sorted(folder.glob("*.json")))
        for f,path in files:
            oid=git("hash-object","-w",str(f.resolve()))
            git("update-index","--add","--cacheinfo","100644,"+oid+","+path)
        return git("write-tree")

@lru_cache(maxsize=1)
def evidence():
    src=source_root();st=candidate_root()
    summary=stage.read(st/"summary.json")
    if summary["policy"]!=stage.POLICY or summary["boxFileSha256"]!=stage.sha(src/"data/advanced_2027_player_box.csv.gz") or summary["rosterSha256"]!=stage.sha(Path(os.environ["PBP_RECOVERY_ROSTER"])):
        raise ValueError("Recovery stage provenance mismatch")
    roster=stage.read(Path(os.environ["PBP_RECOVERY_ROSTER"]))
    logs,day=stage.factual(src,roster["teams"])
    if summary["through"]!=day:raise ValueError("Recovery stage cutoff mismatch")
    boxes=pub.load_box(src/"data/advanced_2027_player_box.csv.gz")
    rows=[]
    for f in sorted((st/"data/advanced_2027_recovery_v2").glob("*.json.gz")):
        r=read_game(f);gid=r["gameId"]
        raw=src/"data/advanced_2027_pbp/games"/(gid+".csv.gz")
        cache=src/"data/advanced_2027_verified_games"/(gid+".json")
        if (r["rawSha256"]!=stage.sha(raw) or r["originalBoxSha256"]!=stage.digest(boxes[gid]) or
            r["strictCacheSha256"]!=(stage.sha(cache) if cache.exists() else None)):
            raise ValueError("Recovery game provenance mismatch")
        if cache.exists() and stage.read(cache).get("lineup") is not None:raise ValueError("Duplicate strict lineup")
        rows.append(r)
    if len(rows)!=summary["sidecarGames"]:raise ValueError("Recovery record count mismatch")
    return logs,rows
def metadata(gid,logs):
    gl=logs.get(gid,{})
    teams=sorted({t for _,t in gl})
    if len(teams)!=2:return None
    first=[];tot=[]
    for t in teams:
        rr=[v for (_,team),v in gl.items() if team==t]
        first.append(rr[0]);tt=[sum(v[j] for v in rr) for j in (10,18,22,23,15)]
        if tt[0]!=rr[0][6]:return None
        tot.append(tt)
    days={int(r[2].replace("-","")) for r in first}
    if len(days)!=1:return None
    venue=({"home":1,"away":-1}.get(first[0][5],0)-{"home":1,"away":-1}.get(first[1][5],0))/2
    return days.pop(),teams,venue,np.asarray(tot)
def defense_hook():
    import rim_defense_data as model
    original=model.load
    def load(root,disruption=False,boards=False):
        base=original(root,disruption,boards)
        if not active(root):return base
        keys,names,boxlogs,events,qa=base;ids={k:i for i,k in enumerate(keys)}
        metric="dreb" if boards=="defensive" else "oreb" if boards else "disruption" if disruption else "rim"
        logs,records=evidence();added=[];count=0
        prior=set(events[:,1])
        for r in records:
            gid=r["gameId"];x=metric_input(r,metric)
            if x is None:continue
            meta=metadata(gid,logs)
            if meta is None:continue
            if int(gid) in prior:raise ValueError("Duplicate defensive evidence")
            es,box,L=x
            result=model.replay(pub,es,box,L,ids,disruption,boards)
            if isinstance(result,str):continue
            if boards:
                j=24 if boards=="defensive" else 23
                seen=Counter(int(row[-1]) for row in result if row[-2]==1)
                target={ids[p+":"+t]:int(v[j]) for (p,t),v in logs.get(gid,{}).items() if p+":"+t in ids and v[9]>0}
                if any(target.get(i,0)!=seen[i] for i in set(target)|set(seen)):continue
            added.extend([[meta[0],int(gid),*v] for v in result]);count+=1
        arr=np.asarray(added,dtype=np.int64)
        merged=np.concatenate((events,arr),axis=0) if len(arr) else events
        print("DAILY_RECOVERY_DEFENSE",metric,count,file=__import__("sys").stderr,flush=True)
        return keys,names,boxlogs,merged,dict(qa,recovered=count)
    model.load=load

def possession_load(original,root):
    import battle_data
    keys,boxlogs,games=original(root)
    ids={k:i for i,k in enumerate(keys)};logs,records=evidence()
    existing={g[1] for g in games};extra=[];decisions=[]
    for r in records:
        gid=r["gameId"];x=metric_input(r,"possession")
        if x is None:continue
        meta=metadata(gid,logs)
        if meta is None:continue
        if gid in existing:raise ValueError("Duplicate possession evidence")
        es,box,L=x;day,teams,venue,tot=meta
        try:rows=battle_data.replay(pub,es,box,L,teams,ids,tot)
        except (ValueError,KeyError,AssertionError,TypeError,IndexError):continue
        extra.append((day,gid,teams,venue,tot,*rows))
        for pid,v in L.items():
            k=pid+":"+str(v["teamId"])
            if k not in ids or not v["boxMinutes"]:continue
            on=v["stats"]["on"]
            decisions.append([day,ids[k],v["boxMinutes"],*[on[s]["oreb"]+on[s]["dreb"] for s in ("off","def")]])
    global _boards
    _boards=(games,np.asarray(decisions,float))
    print("DAILY_RECOVERY_POSSESSION",len(extra),flush=True)
    return keys,boxlogs,sorted([*games,*extra])

def possession_boards(original,root,keys,games):
    strict,extra=_boards
    base=original(root,keys,strict)
    return np.concatenate((base,extra),axis=0) if len(extra) else base
