#!/usr/bin/env python3
"""Research only. Never publish candidate game files or change existing caches."""
import audit as a
from collections import Counter, defaultdict
from pathlib import Path
from copy import deepcopy
import json, math, re, sys, time, urllib.request, urllib.error, types
import numpy as np
# The exact downstream production replay modules are checked out separately.
sys.path.insert(0,str(Path(sys.argv[3]).resolve()))
import battle_data
import rim_defense_data

pub=a.pub
names=a.rd["teams"]
ids={str(p[0])+":"+str(p[2]):i for i,p in enumerate(a.rd["players"])}
assert len(ids)==len(a.rd["players"])
metrics={"rim":{"shot"},"disruption":{"shot","tov"},"oreb":{"shot","oreb","dreb"},"dreb":{"shot","oreb","dreb"},"possession":{"shot","ft"}}
# Preserve original phase-1 controls; a new stat event is never invented.
def prepare(gid,es,box):
    es,n=a.dedup(a.ordered(es)); box,b=a.augment_box(gid,es,box)
    es,z=a.remove_zero_stint(es,box); es,s=a.repair_long_misses(es,box)
    return es,box,dict(duplicateRows=n,verifiedBoxRows=b,zeroStints=z,shotCorrections=s)

def reconcile(es,box):
    """Exact feasible same-clock prefixes. Track all possible event lineups.

    Same positive-time intervals in every feasible ordering: substitution order
    and clock retained. Original stat order and already-valid stat states held.
    """
    teams=sorted({r["team"] for r in box.values()})
    active={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    if len(teams)!=2 or any(len(v)!=5 for v in active.values()):return None,{},0,"starters"
    output=[]; ambiguous=Counter(); changed=0
    for group in a.group_clock(a.ordered(es)):
        snap=lambda:tuple(frozenset(active[t]) for t in teams)
        states=[snap()];subs=[];other=[]
        for e in group:
            if pub.kind(e)=="sub":
                if not a.apply_sub(active,e,box):return None,{},changed,"sub identity/order"
                subs.append(e);states.append(snap())
            else:other.append((len(subs),e))
        valid=[len(s[0])==len(s[1])==5 for s in states]
        if not valid[-1]:return None,{},changed,"unbalanced clock batch"
        opts=[];bad=[]
        for p,e in other:
            k=pub.kind(e)
            isstat=a.stats(e) and e["team_id"] in teams
            if not isstat:choices=list(range(len(states)))
            elif valid[p]:choices=[p]
            else:
                bad.append(len(opts));actors=[]
                if k in ("shot","ft","oreb","dreb","stl","blk","tov","pf"):
                    if e.get("athlete_id_1") in box:actors.append(e["athlete_id_1"])
                    if k=="shot" and pub.make_status(e) and e.get("athlete_id_2") in box:actors.append(e["athlete_id_2"])
                choices=[q for q,s in enumerate(states) if valid[q] and all(p in s[teams.index(box[p]["team"])] for p in actors)]
            if not choices:return None,{},changed,"no actor-consistent placement"
            opts.append(choices)
        if not bad:output.extend(group);continue
        forward=[];lo=0
        for choices in opts:
            q=[c for c in choices if c>=lo]
            if not q:return None,{},changed,"no monotone placement"
            forward.append(q);lo=min(q)
        backward=[None]*len(opts);hi=len(states)-1
        for i in reversed(range(len(opts))):
            q=[c for c in opts[i] if c<=hi]
            if not q:return None,{},changed,"no monotone placement"
            backward[i]=q;hi=max(q)
        for i in bad:
            possible=set(forward[i])&set(backward[i])
            if len({states[q] for q in possible})>1:ambiguous[pub.kind(other[i][1])]+=1
        changed+=len(bad)
        bins=defaultdict(list);lo=0
        for i,(_,e) in enumerate(other):
            q=min(c for c in forward[i] if c in backward[i] and c>=lo)
            bins[q].append(e);lo=q
        for q in range(len(states)):
            output.extend(bins[q])
            if q<len(subs):output.append(subs[q])
    return output,dict(ambiguous),changed,None

def shot_candidate(gid,es,box,old,original_box,corrections):
    sh,sr=pub.shot_game(gid,es,box)
    if sh is None and old.get("shots") is not None and box==original_box and not corrections["shotCorrections"]:
        sh=old["shots"]
    return sh,sr

def box_totals(gid,teams):
    gl=a.logs.get(gid,{})
    totals=[]
    for t in teams:
        rs=[r for (_,team),r in gl.items() if team==t]
        if not rs:return None
        totals.append([sum(r[j] for r in rs) for j in (10,18,22,23,15)])
        if totals[-1][0]!=rs[0][6]:return None
    return np.asarray(totals)

def consumer(gid,es,box,L,amb):
    result={}
    for metric,types_ in metrics.items():
        if set(amb)&types_:
            result[metric]="ambiguous_event";continue
        try:
            if metric=="possession":
                teams=sorted({v["team"] for v in box.values()});tot=box_totals(gid,teams)
                if tot is None:result[metric]="factual_box";continue
                rows=battle_data.replay(pub,es,box,L,teams,ids,tot)
                result[metric]="pass"
            else:
                rows=rim_defense_data.replay(pub,es,box,L,ids,disruption=metric=="disruption",boards=True if metric=="oreb" else "defensive" if metric=="dreb" else False)
                if isinstance(rows,str):result[metric]=rows;continue
                if metric in ("oreb","dreb"):
                    # Same individual winner reconciliation as the frozen model.
                    index=23 if metric=="oreb" else 24
                    seen=Counter(int(row[-1]) for row in rows if row[-2]==1)
                    target={ids[p+":"+t]:int(r[index]) for (p,t),r in a.logs.get(gid,{}).items() if p+":"+t in ids and r[9]>0}
                    if any(target.get(i,0)!=seen[i] for i in set(target)|set(seen)):
                        result[metric]="individual_box_mismatch";continue
                result[metric]="pass"
        except (ValueError,KeyError,AssertionError,TypeError,IndexError) as e:
            result[metric]=type(e).__name__+":"+str(e)[:80]
    return result

def missing_info(gid,es,box):
    missing=defaultdict(list)
    for e in es:
        if pub.kind(e)=="sub":
            for pid in (e.get("athlete_id_1",""),e.get("athlete_id_2","")):
                if a.numeric(pid) and pid not in box:
                    missing[(pid,e["team_id"])].append(e)
    out=[]
    for (pid,t),events in missing.items():
        roster_ok=pid in a.roster and str(a.roster[pid][2])==t
        dirs=[a.direction(e) for e in events if e["athlete_id_1"]==pid]
        has_stat=any(pub.kind(e) not in (None,"sub") and pid in (e.get("athlete_id_1"),e.get("athlete_id_2")) for e in es)
        seconds=[];prev=None
        for e in events:
            if e.get("athlete_id_1")!=pid:continue
            d=a.direction(e);now=sum(pub.elapsed(e))
            if d=="in":prev=now
            elif d=="out" and prev is not None:seconds.append(now-prev);prev=None
        out.append(dict(id=pid,team=t,rosterMatch=roster_ok,verifiedLog=(pid,t) in a.logs.get(gid,{}),directions=dirs,explicitPairs=len(seconds),positiveSeconds=sum(max(x,0) for x in seconds),openEntry=prev is not None,statParticipant=has_stat))
    return out

# A separate tolerance sensitivity test, never used for acceptance.
src=(a.ROOT/"scripts/publish_2027_advanced.py").read_text()
anchor=">max(1.75,.05*r['minutes']):return None,'minutes_disagreement'"
assert src.count(anchor)==1
def tolerant(extra):
    m=types.ModuleType("tolerance_probe");m.__file__=str(a.ROOT/"scripts/publish_2027_advanced.py")
    exec(compile(src.replace(anchor,">max(1.75,.05*r['minutes'])+"+str(extra)+":return None,'minutes_disagreement'"),m.__file__,"exec"),m.__dict__)
    return m
tols={x:tolerant(x) for x in (.25,.5,1.0)}

def official_summary(gid,box,missing):
    """Read-only current ESPN summary. Accept only explicit complete athlete
    rows after verifying every existing box row and both official team scores.
    Never infer minutes from roster membership or absence from a box."""
    url="https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event="+gid
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"kstate-pbp-recovery-audit/2.0"})
        with urllib.request.urlopen(req,timeout=12) as f:doc=json.load(f)
    except (OSError,ValueError) as e:return box,"fetch_failed:"+type(e).__name__,0
    try:
        comp=doc["header"]["competitions"][0]
        if not comp["status"]["type"]["completed"]:return box,"not_final",0
        scores={str(c["team"]["id"]):int(c["score"]) for c in comp["competitors"]}
        if scores!={r["team"]:r["team_score"] for r in box.values()}:return box,"score_mismatch",0
        found={}
        for team in doc["boxscore"]["players"]:
            t=str(team["team"]["id"])
            for group in team["statistics"]:
                labels=[str(x).upper() for x in group["labels"]]
                if not all(k in labels for k in ("MIN","FG","3PT")):continue
                for ar in group["athletes"]:
                    p=str(ar["athlete"]["id"]);v=ar.get("stats") or []
                    if ar.get("didNotPlay") is True or len(v)!=len(labels):continue
                    d=dict(zip(labels,v))
                    if not re.fullmatch(r"\d+(?:\.\d+)?",str(d["MIN"])):continue
                    fg=list(map(int,str(d["FG"]).split("-")));three=list(map(int,str(d["3PT"]).split("-")))
                    if len(fg)!=2 or len(three)!=2:continue
                    starter=ar.get("starter")
                    if not isinstance(starter,bool):continue
                    found[p]={"team":t,"minutes":float(d["MIN"]),"started":starter,"fgm":fg[0],"fga":fg[1],"three_pm":three[0],"three_pa":three[1],"team_score":scores[t],"ast":int(d.get("AST",0)),"reb":int(d.get("REB",0)),"position":a.roster.get(p,["","","",""])[3]}
        fields=("team","minutes","started","fgm","fga","three_pm","three_pa","team_score")
        for p,r in box.items():
            if p not in found or any(found[p][k]!=r[k] for k in fields):return box,"existing_box_mismatch",0
        out=dict(box)
        for m in missing:
            p,t=m["id"],m["team"]
            if m["rosterMatch"] and p in found and found[p]["team"]==t:out[p]=found[p]
        # All missing participants need source confirmation before retrying.
        return out,"verified_rows" if len(out)>len(box) else "no_missing_player_box",len(out)-len(box)
    except (KeyError,ValueError,TypeError,IndexError):return box,"schema_or_stats",0

def accum(bucket,L,position_only=False):
    for p,r in L.items():
        key=p+":"+str(r["teamId"])
        q=bucket.setdefault(key,dict(games=0,minutes=0.,roles=[0.]*5,stats=defaultdict(float)))
        q["games"]+=1;q["minutes"]+=r["stats"]["on"]["minutes"]
        for i,v in enumerate(r["positions"]):q["roles"][i]+=v
        if not position_only:
            for status in ("on","off"):
                for side in ("off","def"):
                    for k,v in r["stats"][status][side].items():
                        q["stats"][(status,side,k)]+=v
def net_efg(q):
    if not q:return None
    v=q["stats"]
    def e(s,d):
        n=v[(s,d,"fga")]
        return (v[(s,d,"fgm")]+.5*v[(s,d,"threeM")])/n if n else None
    vals=[e(s,d) for s in ("on","off") for d in ("off","def")]
    if any(x is None for x in vals):return None
    return 100*(vals[0]-vals[1]-vals[2]+vals[3])
def combine(old,new):
    r=deepcopy(old)
    for p,q in new.items():
        z=r.setdefault(p,dict(games=0,minutes=0.,roles=[0.]*5,stats=defaultdict(float)))
        z["games"]+=q["games"];z["minutes"]+=q["minutes"]
        for i,v in enumerate(q["roles"]):z["roles"][i]+=v
        for k,v in q["stats"].items():z["stats"][k]+=v
    return r
def dist(values):
    if not values:return {}
    return dict(n=len(values),median=round(float(np.median(values)),3),p90=round(float(np.percentile(values,90)),3),max=round(float(max(values)),3))

def run():
    baseline=Counter(); counts=Counter(); reasons=Counter(); missing_summary=Counter(); minute_summary=Counter()
    old_consumers={m:Counter() for m in metrics}; new_consumers={m:Counter() for m in metrics}
    ambiguous_events=Counter(); ambiguous_games=Counter(); records=[]; pending_api=[]
    old_all={};new_full={};new_pos={};control_delta=Counter();control_examples=[]
    for f in sorted(a.games.glob("*.csv.gz")):
        gid=f.name[:-7];raw=pub.read_csv(f);box=a.boxes.get(gid)
        old=json.loads((a.cache/(gid+".json")).read_text()) if (a.cache/(gid+".json")).exists() else {}
        baseline["source"]+=1
        if not box:reasons["missing_box"]+=1;continue
        had_sh=old.get("shots") is not None;had_L=old.get("lineup") is not None
        baseline["shot"]+=had_sh;baseline["lineup"]+=had_L
        sh,sr=pub.shot_game(gid,raw,box)
        line,lr=pub.lineup_game(gid,raw,box,sh if sh is not None else old.get("shots"),a.roster)
        if had_L:
            accum(old_all,old["lineup"])
            control_delta["exact"]+=line==old["lineup"]
            if line!=old["lineup"]:
                control_delta["different"]+=1
                if line is None:control_delta["strict_replay_rejected"]+=1;why=lr
                else:
                    why="cache_payload_changed"
                    if line.keys()!=old["lineup"].keys():control_delta["identity_difference"]+=1
                    common=line.keys()&old["lineup"].keys()
                    m=max((abs(line[p]["stats"]["on"]["minutes"]-old["lineup"][p]["stats"]["on"]["minutes"]) for p in common),default=0.)
                    n=sum(line[p]["positions"]!=old["lineup"][p]["positions"] for p in common)
                    ev=sum(line[p]["stats"]["on"]["off"]!=old["lineup"][p]["stats"]["on"]["off"] or line[p]["stats"]["on"]["def"]!=old["lineup"][p]["stats"]["on"]["def"] for p in common)
                    control_delta["minute_difference"]+=m>1e-5
                    control_delta["position_difference"]+=n>0
                    control_delta["on_stat_difference"]+=ev>0
                control_examples.append({"gameId":gid,"reason":why})
            # Actual consumer checks against original cache; no modifications.
            for m,v in consumer(gid,raw,box,old["lineup"],{}).items():old_consumers[m][v]+=1
            continue
        counts["rejectedExamined"]+=1
        es,b,fix=prepare(gid,raw,box)
        row=dict(gameId=gid,originalReason=lr,fixes=fix)
        if lr=="minutes_disagreement":
            me=a.minute_error(raw,box)
            if me:
                row["minuteError"]=me
                for extra,mod in tols.items():
                    if me["over"]==1 and me["maxOver"]<=extra+1e-8:
                        test,why=mod.lineup_game(gid,raw,box,sh if sh is not None else old.get("shots"),a.roster)
                        if test is not None:minute_summary[str(extra)]+=1
        sh2,sr2=shot_candidate(gid,es,b,old,box,fix)
        if sh2 is None:
            row["status"]="shot_rejected";reasons["shot:"+str(sr2)]+=1;records.append(row);continue
        if not had_sh:counts["shotCandidates"]+=1
        L,reason=pub.lineup_game(gid,es,b,sh2,a.roster)
        amb={};moved=0
        if L is None and reason in ("incomplete_substitution_batch","not_five_active"):
            adj,amb,moved,why=reconcile(es,b)
            row["reconcileFailure"]=why
            if adj is not None:
                L,reason=pub.lineup_game(gid,adj,b,sh2,a.roster)
                if L is not None:es=adj
        if L is None and reason=="unmatched_substitution_ids":
            missing=missing_info(gid,es,b)
            row["missing"]=missing
            missing_summary["games"]+=1
            for m in missing:
                missing_summary["athleteGamePairs"]+=1
                missing_summary["rosterMatched"]+=m["rosterMatch"]
                missing_summary["verifiedLog"]+=m["verifiedLog"]
                missing_summary["positiveExplicitStint"]+=m["positiveSeconds"]>0
                missing_summary["noStatParticipant"]+=not m["statParticipant"]
                missing_summary["sameClockOnly"]+=m["explicitPairs"]>0 and m["positiveSeconds"]==0 and not m["openEntry"]
            pending_api.append((gid,es,b,sh2,fix,box,old,row,missing))
        if L is None:
            row["status"]="rejected";row["remaining"]=reason;reasons[str(reason)]+=1;records.append(row);continue
        row["ambiguity"]=amb;row["movedEvents"]=moved
        counts["positionCandidates"]+=1;accum(new_pos,L,True)
        if amb:
            counts["ambiguousPositionOnly"]+=1
            ambiguous_events.update(amb);ambiguous_games.update(amb.keys())
            row["status"]="position_only"
        else:
            counts["fullLineupCandidates"]+=1;accum(new_full,L)
            row["status"]="full_candidate"
        checks=consumer(gid,es,b,L,amb)
        row["consumers"]=checks
        for m,v in checks.items():new_consumers[m][v]+=1
        records.append(row)
    assert baseline==Counter(source=2238,shot=2187,lineup=1778),baseline
    assert counts["rejectedExamined"]==460
    # API probe is restricted to a systematic 30-game sample (not all 130);
    # if unavailable, it does not affect the pinned national study.
    probe=Counter();probe_rows=[]
    sample=sorted(pending_api,key=lambda x:x[0])
    if len(sample)>30:sample=[sample[int((i+.5)*len(sample)/30)] for i in range(30)]
    for gid,es,b,sh,fix,original,old,row,missing in sample:
        if not missing:continue
        probe["attempted"]+=1
        b2,status,n=official_summary(gid,b,missing)
        probe[status]+=1;probe["newBoxRows"]+=n
        result={"gameId":gid,"status":status,"rowsAdded":n}
        if n:
            sx,sr=pub.shot_game(gid,es,b2)
            if sx is not None:
                L,reason=pub.lineup_game(gid,es,b2,sx,a.roster);amb={}
                if L is None and reason in ("incomplete_substitution_batch","not_five_active"):
                    adj,amb,_,_=reconcile(es,b2)
                    if adj is not None:
                        L,reason=pub.lineup_game(gid,adj,b2,sx,a.roster)
                        if L is not None:es=adj
                if L is not None:
                    probe["positionCandidates"]+=1
                    if not amb:probe["fullCandidates"]+=1
                    result["consumers"]=consumer(gid,es,b2,L,amb)
                result["remaining"]=reason
            else:result["remaining"]=sr
        probe_rows.append(result)
        if probe["attempted"]>=5 and probe["fetch_failed:URLError"]+probe["fetch_failed:TimeoutError"]>=5 and probe["newBoxRows"]==0:break
        time.sleep(.3)
    full=combine(old_all,new_full);pos=combine(old_all,new_pos)
    changes=[];efg=[]
    for p,q in new_pos.items():
        b=old_all.get(p);f=full.get(p);v=pos[p]
        o1=net_efg(b);o2=net_efg(f)
        if o1 is not None and o2 is not None and p in new_full:efg.append(abs(o2-o1))
        name=a.roster.get(p.split(":")[0],[None,p])[1]
        changes.append({"player":name,"key":p,"baseGames":b["games"] if b else 0,"addedPositionGames":q["games"],"addedPositionMinutes":round(q["minutes"],2),"addedFullGames":new_full.get(p,{}).get("games",0),"addedFullMinutes":round(new_full.get(p,{}).get("minutes",0),2),"baseOnOffEfgMargin":round(o1,2) if o1 is not None else None,"candidateOnOffEfgMargin":round(o2,2) if o2 is not None else None,"positionShareChange":round(max(abs(100*(v["roles"][i]/sum(v["roles"])-b["roles"][i]/sum(b["roles"]))) for i in range(5)),2) if b and sum(b["roles"])>0 and sum(v["roles"])>0 else None})
    kstate=[r for r in changes if r["key"].endswith(":2306")]
    summary=dict(baseline=dict(baseline),candidates=dict(counts),remaining=dict(reasons),ambiguousEvents=dict(ambiguous_events),ambiguousGamesByType=dict(ambiguous_games),missingIds=dict(missing_summary),minutesSensitivity=dict(minute_summary),controlReplay=dict(control_delta),baselineConsumerPass={m:c["pass"] for m,c in old_consumers.items()},candidateConsumerPass={m:c["pass"] for m,c in new_consumers.items()},candidateConsumerReasons={m:dict(c) for m,c in new_consumers.items()},officialSummaryProbe=dict(probe),playerImpact=dict(playersWithAdditionalPositionMinutes=sum(r["addedPositionMinutes"]>0 for r in changes),playersWithAdditionalFullMinutes=sum(r["addedFullMinutes"]>0 for r in changes),absOnOffEfgMarginDelta=dist(efg),maxPositionShareDelta=dist([r["positionShareChange"] for r in changes if r["positionShareChange"] is not None]),kstate=kstate),scope="Pinned shadow candidates; API probe separate and not added to national counts. Position percentages remain existing estimated role method. No model scores recalculated or production writes.")
    a.OUT.mkdir(parents=True,exist_ok=True)
    for fname,obj in (("phase2-summary.json",summary),("phase2-game-audit.json",records),("phase2-control-differences.json",control_examples),("phase2-official-probe.json",probe_rows),("phase2-player-impact.json",changes)):
        (a.OUT/fname).write_text(json.dumps(obj,indent=2))
    print("PBP_PHASE2_SUMMARY="+json.dumps(summary,sort_keys=True),flush=True)
if __name__=="__main__":run()
