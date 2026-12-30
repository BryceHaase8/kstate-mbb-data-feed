"""Conservative PBP recovery V2.0, extracted from the validated shadow study.
Pure deterministic transforms. No network, publishing, or global dataset state.
"""
from collections import Counter, defaultdict
from itertools import groupby
import math, re
import publish_2027_advanced as pub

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
def remove_zero_stint(es,box,roster):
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
def augment_box(gid,es,box,roster,logs):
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
    """Exact feasible same-clock prefixes. Track all possible event lineups.

    Same positive-time intervals in every feasible ordering: substitution order
    and clock retained. Original stat order and already-valid stat states held.
    """
    teams=sorted({r["team"] for r in box.values()})
    active={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    if len(teams)!=2 or any(len(v)!=5 for v in active.values()):return None,{},0,"starters"
    output=[]; ambiguous=Counter(); changed=0
    for group in group_clock(ordered(es)):
        snap=lambda:tuple(frozenset(active[t]) for t in teams)
        states=[snap()];subs=[];other=[]
        for e in group:
            if pub.kind(e)=="sub":
                if not apply_sub(active,e,box):return None,{},changed,"sub identity/order"
                subs.append(e);states.append(snap())
            else:other.append((len(subs),e))
        valid=[len(s[0])==len(s[1])==5 for s in states]
        if not valid[-1]:return None,{},changed,"unbalanced clock batch"
        opts=[];bad=[]
        for p,e in other:
            k=pub.kind(e)
            isstat=stats(e) and e["team_id"] in teams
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


def prepare(gid,es,box,roster,logs):
    es,n=dedup(ordered(es)); box,b=augment_box(gid,es,box,roster,logs)
    es,z=remove_zero_stint(es,box,roster); es,s=repair_long_misses(es,box)
    return es,box,dict(duplicateRows=n,verifiedBoxRows=b,zeroStints=z,shotCorrections=s)
