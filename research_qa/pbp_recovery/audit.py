#!/usr/bin/env python3
"""Read-only national recovery audit. Candidate transforms never write source/cache files."""
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import groupby
from pathlib import Path
import importlib.util, json, math, re, sys

ROOT=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve()
spec=importlib.util.spec_from_file_location("pub", ROOT/"scripts/publish_2027_advanced.py")
pub=importlib.util.module_from_spec(spec)
spec.loader.exec_module(pub)
data=ROOT/"data"
games=data/"advanced_2027_pbp/games"
cache=data/"advanced_2027_verified_games"
boxes=pub.load_box(data/"advanced_2027_player_box.csv.gz")
rd=json.loads((data/"roster_2027_advanced.json").read_text())
roster={str(p[0]):p for p in rd["players"]}
team_names={v:k for k,v in rd["teams"].items()}
def key(e):
    return (e["period_number"],e["clock_display_value"])
def numeric(x):
    return str(x or "").isdigit()
def group_clock(es):
    # Retain stable source order within a period. Never merge halftime/OT boundaries.
    return [list(g) for _,g in groupby(es,key=key)]
def ordered(es):
    return [e for _,e in sorted(enumerate(es),key=lambda z:(sum(pub.elapsed(z[1])),int(z[1]["period_number"]),z[0]))]
def stats(e):
    return pub.kind(e) not in (None,"sub")
def direction(e):
    t=e["text"].lower()
    return "in" if "subbing in" in t else "out" if "subbing out" in t else None
def single(e):
    return pub.kind(e)=="sub" and numeric(e.get("athlete_id_1")) and not numeric(e.get("athlete_id_2")) and direction(e)
def dedup(es):
    out=[]; removed=0
    # Exact duplicate single-player directions within a clock, with no inverse
    # transition for that athlete and no intervening statistical event.
    for group in group_clock(es):
        seen=set()
        for e in group:
            if stats(e): seen.clear()
            if single(e):
                p=e["athlete_id_1"]; t=e["team_id"]; d=direction(e)
                sig=(t,p,d,e["text"],e["type_text"])
                if sig in seen:
                    removed+=1; continue
                seen={s for s in seen if not (s[0]==t and s[1]==p and s[2]!=d)}
                seen.add(sig)
            out.append(e)
    return out,removed
def remove_zero_stint(es,box):
    # Only drop a roster-confirmed omitted athlete's explicit in/out at the
    # same period/clock with no statistical event between them. No minutes or
    # player identity are invented. The rest of the batch is preserved.
    out=[]; removed=0
    for group in group_clock(es):
        drop=set()
        for i,e in enumerate(group):
            p=e.get("athlete_id_1",""); t=e.get("team_id","")
            if not(single(e) and direction(e)=="in" and p not in box and p in roster and str(roster[p][2])==t): continue
            for j in range(i+1,len(group)):
                f=group[j]
                if stats(f): break
                if f.get("athlete_id_1")==p and pub.kind(f)=="sub":
                    if single(f) and direction(f)=="out" and f["team_id"]==t:
                        drop.update((i,j));removed+=1
                    break
        out.extend(e for i,e in enumerate(group) if i not in drop)
    return out,removed
# Only already verified factual player logs may supply an omitted box row.
# Source values, not roster alone, establish participation and official stats.
logs=defaultdict(dict)
for path in sorted((ROOT/"public/portal_game_logs_2027").glob("games_*.json")):
    doc=json.loads(path.read_text()); fields=doc["fields"]; ix={f:i for i,f in enumerate(fields)}
    for p,rows in doc["players"].items():
        for r in rows:
            if r[ix["team"]] not in team_names: continue
            logs[str(r[ix["gameId"]])][(str(p),team_names[r[ix["team"]]])]=r
def augment_box(gid,es,box):
    out=dict(box); n=0
    for e in es:
        if pub.kind(e)!="sub":continue
        t=e.get("team_id","")
        for p in (e.get("athlete_id_1",""),e.get("athlete_id_2","")):
            if p in out or not numeric(p):continue
            if p not in roster or str(roster[p][2])!=t:continue
            r=logs.get(gid,{}).get((p,t))
            if r is None:continue
            out[p]={"team":t,"minutes":float(r[9]),"started":bool(r[8]),"fga":int(r[18]),"fgm":int(r[17]),"three_pa":int(r[20]),"three_pm":int(r[19]),"team_score":int(r[6]),"ast":r[12],"reb":r[11],"position":roster[p][3]}
            n+=1
    return out,n
def shot_counts(es,box):
    counts=defaultdict(lambda:[0,0,0,0])
    for e in es:
        if pub.kind(e)!="shot":continue
        p=e.get("athlete_id_1","")
        if p not in box or box[p]["team"]!=e["team_id"]:return None
        a=counts[p];m=int(pub.make_status(e));t=int(pub.shot_three(e))
        for i,v in enumerate((1,m,t,m*t)):a[i]+=v
    return counts
def repair_long_misses(es,box):
    counts=shot_counts(es,box)
    if counts is None:return es,0
    frame=pub.coordinate_frame(es)
    if frame is None:return es,0
    deficits={}
    for p,r in box.items():
        if any(r[k] is None for k in ("fga","fgm","three_pa","three_pm")):return es,0
        a=counts[p];d=[r[k]-a[i] for i,k in enumerate(("fga","fgm","three_pa","three_pm"))]
        if d[0] or d[1] or d[3] or d[2]<0:return es,0
        if d[2]:deficits[p]=d[2]
    selected=set()
    for p,n in deficits.items():
        candidates=[]
        for i,e in enumerate(es):
            if e.get("athlete_id_1")!=p or pub.kind(e)!="shot" or pub.make_status(e) or pub.shot_three(e):continue
            m=re.search(r"\b(\d{1,2})\s*[- ]\s*foot\b",e["text"].lower())
            x,y=pub.number(e.get("coordinate_x")),pub.number(e.get("coordinate_y"))
            pt=pub.court_candidate(x,y,frame) if x is not None and y is not None else None
            if m and int(m[1])>=23 and pt and math.hypot(pt[0],pt[1]-pub.RIM)>=23:
                candidates.append(i)
        if len(candidates)!=n:return es,0
        selected.update(candidates)
    return [dict(e,type_text=e["type_text"]+" three point") if i in selected else e for i,e in enumerate(es)],len(selected)

def apply_sub(active,e,box):
    a,b,t=e.get("athlete_id_1",""),e.get("athlete_id_2",""),e["team_id"]
    if t not in active:return False
    ac=active[t]
    if a in box and b in box and a!=b and box[a]["team"]==box[b]["team"]==t:
        if (a in ac)==(b in ac):return False
        old,new=(a,b) if a in ac else (b,a);ac.remove(old);ac.add(new);return True
    if a in box and box[a]["team"]==t and (not numeric(b) or b not in box):
        d=direction(e)
        if d=="in" and a not in ac:ac.add(a);return True
        if d=="out" and a in ac:ac.remove(a);return True
    return False

def reconcile(es,box):
    """Reorder only invalid same-clock statistical-event attributions.

    Preserve substitution order, stat order and every originally valid
    stat's lineup. Enumerate feasible prefix placements for invalid stats
    with known on-court actor constraints. Flag multiple distinct lineups
    as ambiguous even when one canonical ordering passes minutes/score QA.
    """
    teams=sorted({r["team"] for r in box.values()})
    if len(teams)!=2:return None,0,0,"two teams"
    active={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    if any(len(v)!=5 for v in active.values()):return None,0,0,"starters"
    out=[]; changed=0; ambiguous=0
    for group in group_clock(ordered(es)):
        def snapshot():
            return tuple(frozenset(active[t]) for t in teams)
        states=[snapshot()]; subs=[]; other=[]
        for e in group:
            if pub.kind(e)=="sub":
                if not apply_sub(active,e,box):return None,changed,ambiguous,"sub identity/order"
                subs.append(e); states.append(snapshot())
            else:other.append((len(subs),e))
        valid=[len(s[0])==len(s[1])==5 for s in states]
        if not valid[-1]:return None,changed,ambiguous,"unbalanced clock batch"
        # Original valid statistical events are hard anchors. Non-stat rows
        # have no effect on attribution and may move within the same clock.
        opts=[]; bad=[]
        for p,e in other:
            isstat=stats(e) and e["team_id"] in teams
            if not isstat: choices=list(range(len(states)))
            elif valid[p]:choices=[p]
            else:
                bad.append(len(opts))
                actors=[]
                if pub.kind(e) in ("shot","ft","oreb","dreb","stl","blk","tov","pf"):
                    a=e.get("athlete_id_1","")
                    if a in box:actors.append(a)
                    b=e.get("athlete_id_2","")
                    if pub.kind(e)=="shot" and pub.make_status(e) and b in box:actors.append(b)
                choices=[q for q,s in enumerate(states) if valid[q] and all(a in s[teams.index(box[a]["team"])] for a in actors)]
            if not choices:return None,changed,ambiguous,"no actor-consistent placement"
            opts.append(choices)
        if not bad:
            out.extend(group);continue
        # Nondecreasing feasible prefixes (order of statistical events kept).
        forward=[]; lo=0
        for choices in opts:
            q=[c for c in choices if c>=lo]
            if not q:return None,changed,ambiguous,"no monotone placement"
            forward.append(q);lo=min(q)
        backward=[None]*len(opts); hi=len(states)-1
        for i in reversed(range(len(opts))):
            q=[c for c in opts[i] if c<=hi]
            if not q:return None,changed,ambiguous,"no monotone placement"
            backward[i]=q;hi=max(q)
        for i in bad:
            possible=set(forward[i])&set(backward[i])
            if len({states[q] for q in possible})>1:ambiguous+=1
        changed+=len(bad)
        # Canonical representative solely for testing the clock reconstruction;
        # ambiguous attribution NEVER counts as an on/off recovery.
        bins=defaultdict(list); lo=0
        for i,(_,e) in enumerate(other):
            q=min(c for c in forward[i] if c in backward[i] and c>=lo)
            bins[q].append(e);lo=q
        for q in range(len(states)):
            out.extend(bins[q])
            if q<len(subs):out.append(subs[q])
    return out,changed,ambiguous,None

def minute_error(es,box):
    # Independent clock-only replay, no inference. Used for tolerance study.
    teams=sorted({r["team"] for r in box.values()})
    active={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    sec=defaultdict(float);last=0
    try:
        for e in ordered(es):
            t=sum(pub.elapsed(e))
            if t>last:
                if any(len(a)!=5 for a in active.values()):return None
                for a in active.values():
                    for p in a:sec[p]+=t-last
            last=t
            if pub.kind(e)=="sub" and not apply_sub(active,e,box):return None
        total=2400+max(0,max(int(e["period_number"]) for e in es)-2)*300
        if any(len(a)!=5 for a in active.values()):return None
        for a in active.values():
            for p in a:sec[p]+=total-last
        dif=[(abs(sec[p]/60-r["minutes"]),max(1.75,.05*r["minutes"])) for p,r in box.items()]
        return {"max":round(max(x for x,_ in dif),3),"over":sum(x>t for x,t in dif),"maxOver":round(max(x-t for x,t in dif),3)}
    except (ValueError,TypeError,KeyError):return None

def audit():
    total=Counter();reasons=Counter();remaining=Counter();recoveries=Counter();shot_fails=Counter();rows=[]
    for f in sorted(games.glob("*.csv.gz")):
        gid=f.name[:-7]; es=pub.read_csv(f); box=boxes.get(gid)
        old=json.loads((cache/(gid+".json")).read_text()) if (cache/(gid+".json")).exists() else {}
        had_shot=old.get("shots") is not None; had_lineup=old.get("lineup") is not None
        total["source"]+=1; total["publishedShots"]+=had_shot; total["publishedLineups"]+=had_lineup
        if not box:remaining["no_box"]+=1;continue
        shot,sreason=pub.shot_game(gid,es,box)
        # Re-run strict control on all archived games; cached baseline remains
        # untouched and is authoritative for published coverage.
        if had_shot:
            total["strictShotControlPass"]+=shot is not None
            total["strictShotControlExact"]+=shot==old["shots"]
        strict_shot=shot if shot is not None else old.get("shots")
        line,lreason=pub.lineup_game(gid,es,box,strict_shot,roster)
        if had_lineup:
            total["strictLineupControlPass"]+=line is not None
            total["strictLineupControlExact"]+=line==old["lineup"]
            continue
        reasons[lreason or "strict_replay_pass"]+=1
        row={"gameId":gid,"originalShotReason":sreason,"originalLineupReason":lreason,"cachedShot":had_shot}
        if sreason:shot_fails[sreason]+=1
        if lreason=="minutes_disagreement":row["minuteError"]=minute_error(es,box)
        # Test corrections cumulatively. Record actual strict acceptance after
        # each step rather than summing overlapping rejection categories.
        es1,n=dedup(ordered(es)); row["duplicateRowsRemoved"]=n
        box2,n=augment_box(gid,es1,box);row["verifiedBoxRowsAdded"]=n
        es2,n=remove_zero_stint(es1,box2);row["zeroStintsRemoved"]=n
        es3,n=repair_long_misses(es2,box2);row["missedThreesCorrected"]=n
        sh,sr=pub.shot_game(gid,es3,box2)
        if not had_shot and sh is not None:total["candidateNewShots"]+=1
        # Baseline cached shot results may not exactly replay current source;
        # use cached result only for an unchanged shooting/box input.
        if sh is None and had_shot and box2==box and not row["missedThreesCorrected"]:sh=old["shots"]
        if sh is None:
            remaining["shot:"+str(sr)]+=1;row["final"]="shot:"+str(sr);rows.append(row);continue
        li,lr=pub.lineup_game(gid,es3,box2,sh,roster)
        if li is not None:
            label="strict replay" if line is not None else "+".join(k for k,v in [("duplicates",row["duplicateRowsRemoved"]),("verified box",row["verifiedBoxRowsAdded"]),("zero stint",row["zeroStintsRemoved"]),("shot classification",row["missedThreesCorrected"])] if v) or "other"
            recoveries[label]+=1;total["candidateNewLineups"]+=1;row["final"]="candidate_verified";rows.append(row);continue
        if lr in ("incomplete_substitution_batch","not_five_active"):
            adj,changed,amb,why=reconcile(es3,box2)
            row.update(reconciledEvents=changed,ambiguousEvents=amb,reconcileFailure=why)
            if adj is not None:
                li,lr=pub.lineup_game(gid,adj,box2,sh,roster)
                if li is not None and amb==0:
                    recoveries["unique same-clock reconciliation"]+=1;total["candidateNewLineups"]+=1;row["final"]="candidate_verified";rows.append(row);continue
                if li is not None:
                    total["clockOnlyCandidates"]+=1;row["final"]="clock_only_ambiguous_attribution";remaining[row["final"]]+=1;rows.append(row);continue
        row["final"]=lr or "unknown";remaining[row["final"]]+=1;rows.append(row)
    summary={"baseline":dict(total),"originalLineupReasons":dict(reasons),"originalShotReasons":dict(shot_fails),"candidateRecoveryReasons":dict(recoveries),"remainingReasons":dict(remaining),"minutesDisagreement":[r["minuteError"] for r in rows if r.get("minuteError") is not None],"scope":"Research candidates only; no production writes. Independently replayed consumers not yet validated."}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2))
    (OUT/"rejected-game-audit.json").write_text(json.dumps(rows,indent=2))
    print("PBP_RECOVERY_SUMMARY="+json.dumps(summary,sort_keys=True),flush=True)
    assert total["source"]==2238 and total["publishedShots"]==2187 and total["publishedLineups"]==1778,"Pinned baseline changed"
    assert len(rows)==460,"Unexpected missing-box or audit coverage"
if __name__=="__main__":audit()
