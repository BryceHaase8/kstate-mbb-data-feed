"""Partial lineup local anchor study. Diagnostic only, never a new cache.
Two-sided support means two disjoint portions of the observed source imply
the same five; it does not prove that an unrecorded substitution did not occur.
Challenge the method against verified source replays with hidden sub batches.
"""
import argparse,collections,json,sys
from pathlib import Path
import publish_2027_advanced as pub
import pbp_recovery_core as core
import pbp_recovery_stage as stage
from pbp_recovery_reader import read_game
from pbp_v3_audit import db

def direction_facts(batch,team,box):
    """Only explicitly directional single-athlete rows establish membership.
    Any uninterpretable substitution for this team splits the interval but
    provides no directional evidence. Never guess a paired sub's direction.
    """
    ins=set();outs=set()
    for e in batch:
        if pub.kind(e)!="sub":continue
        if e["team_id"] not in {r["team"] for r in box.values()}:return set(),set()
        if e["team_id"]!=team:continue
        p=e.get("athlete_id_1","");b=e.get("athlete_id_2","")
        d=core.direction(e)
        if p not in box or box[p]["team"]!=team or core.numeric(b) or d is None:return set(),set()
        (ins if d=="in" else outs).add(p)
    # At a clock with an in-and-out player, endpoint membership is unclear.
    both=ins&outs
    return ins-both,outs-both

def actors(batch,team,box):
    known=set()
    for e in batch:
        k=pub.kind(e)
        if k is None or k=="sub" or e["team_id"]!=team or db(e):continue
        a=e.get("athlete_id_1","");b=e.get("athlete_id_2","")
        if core.numeric(a):
            if a not in box or box[a]["team"]!=team:return None
            known.add(a)
        elif k in ("shot","ft"):return None
        if k=="shot" and pub.make_status(e) and core.numeric(b):
            if b not in box or box[b]["team"]!=team or a==b:return None
            known.add(b)
    return known

def anchored_segments(es,box,team):
    """Return (start,end,lineup,tier) only for locally identified intervals.
    Left support = explicit entrants or starters + first-half event actors.
    Right support = explicit departures + second-half event actors.
    The two support sets use disjoint event clocks and opposite boundaries.
    No inference crosses halftime or an unknown substitution boundary.
    """
    teams={r["team"] for r in box.values()}
    if len(teams)!=2 or not es or any(pub.elapsed(e) is None for e in es):return []
    out=[]
    for period,group in __import__("itertools").groupby(core.ordered(es),key=lambda e:int(e["period_number"])):
        batch=list(group);start,end=pub.elapsed(dict(period_number=str(period),clock_display_value="20:00" if period<=2 else "5:00"))[0],None
        end=start+(1200 if period<=2 else 300)
        groups=core.group_clock(batch)
        start_support={p for p,v in box.items() if v["team"]==team and v["started"]} if period==1 else set()
        if len(start_support)!=5:start_support=set()
        left=start;inbound=start_support;observed=[];bad=False
        def close(right,outbound):
            if right<=left or bad:return
            mid=(left+right)/2
            a=set(inbound);b=set(outbound)
            for clock,s in observed:
                (a if clock<=mid else b).update(s)
            union=a|b
            if len(union)!=5:return
            if any(p not in box or box[p]["team"]!=team or box[p]["minutes"]<=0 for p in union):return
            out.append((left,right,frozenset(union),"dual" if a==b==union else "union"))
        for g in groups:
            clock=sum(pub.elapsed(g[0]))
            own_sub=any(pub.kind(e)=="sub" and (e["team_id"]==team or e["team_id"] not in teams) for e in g)
            if own_sub:
                incoming,outgoing=direction_facts(g,team,box)
                close(clock,outgoing)
                # Same-clock stat events might be on either side of the sub.
                # Exclude them from both anchor sets.
                left=clock;inbound=incoming;observed=[];bad=False
            else:
                a=actors(g,team,box)
                if a is None:bad=True
                else:observed.append((clock,a))
        close(end,set())
    return out

def intersect(a,b):
    i=j=0;out=[]
    while i<len(a) and j<len(b):
        x,y=a[i],b[j];l=max(x[0],y[0]);r=min(x[1],y[1])
        if l<r:out.append((l,r,(x[2],y[2]),"dual" if x[3]==y[3]=="dual" else "union"))
        if x[1]<=y[1]:i+=1
        if y[1]<=x[1]:j+=1
    return out

def candidate(es,box):
    teams=sorted({r["team"] for r in box.values()})
    if len(teams)!=2:return []
    rows=intersect(*(anchored_segments(es,box,t) for t in teams))
    # Partial observed time cannot exceed even the rounded official box time
    # by more than one minute; hold the entire candidate tier if it does.
    for tier in ("dual","all"):
        rr=[r for r in rows if tier=="all" or r[3]=="dual"]
        mins=collections.Counter()
        for l,r,ss,_ in rr:
            for s in ss:
                for p in s:mins[p]+=(r-l)/60
        if any(v>box[p]["minutes"]+1 for p,v in mins.items()):
            if tier=="dual":return []
            rows=[r for r in rows if r[3]=="dual"]
    assert all(rows[i][1]<=rows[i+1][0] for i in range(len(rows)-1))
    return rows

def truth(es,box):
    """Reference clock replay for already strict-accepted games only."""
    teams=sorted({v["team"] for v in box.values()})
    active={t:{p for p,v in box.items() if v["team"]==t and v["started"]} for t in teams}
    out=[];prev=0.
    # Match the strict publisher: stable raw source order at equal absolute
    # clock, including 1H 0:00 / 2H 20:00 (and overtime) boundaries.
    # V2 core.ordered deliberately adds a period tie-break, which is not the
    # legacy reference ordering. Never normalize the reference for a challenge.
    for e in sorted(es,key=lambda e:sum(pub.elapsed(e))):
        clock=sum(pub.elapsed(e))
        if clock>prev:
            if any(len(active[t])!=5 for t in teams):raise ValueError("reference_not_five")
            out.append((prev,clock,tuple(frozenset(active[t]) for t in teams),"truth"))
        if pub.kind(e)=="sub" and not core.apply_sub(active,e,box):
            raise ValueError("reference_substitution")
        prev=clock
    end=2400+300*(max(int(e["period_number"]) for e in es)-2)
    if end>prev:
        if any(len(active[t])!=5 for t in teams):raise ValueError("reference_not_five")
        out.append((prev,end,tuple(frozenset(active[t]) for t in teams),"truth"))
    if abs(sum(r-l for l,r,_,_ in out)-end)>1e-7:raise ValueError("reference_clock")
    return out

def compare(rows,reference):
    c=collections.Counter();i=j=0
    while i<len(rows) and j<len(reference):
        x,y=rows[i],reference[j];l=max(x[0],y[0]);r=min(x[1],y[1])
        if l<r:
            for tier in ("all", "dual") if x[3]=="dual" else ("all",):
                c[tier+"_seconds"]+=r-l
                c[tier+"_incorrect_seconds"]+=(r-l) if x[2]!=y[2] else 0
        if x[1]<=y[1]:i+=1
        if y[1]<=x[1]:j+=1
    assert c["all_seconds"]==sum(r-l for l,r,_,_ in rows)
    return c

def hide_batch(es,box):
    """Deterministic challenge: remove one complete observed team sub batch.
    Keep all other events, including actors, so tests reveal invisible errors.
    """
    teams=sorted({r["team"] for r in box.values()});options=[]
    for g in core.group_clock(core.ordered(es)):
        if int(g[0]["period_number"])!=1:continue
        clock=sum(pub.elapsed(g[0]))
        if not 120<=clock<=1080:continue
        for t in teams:
            indices={id(e) for e in g if pub.kind(e)=="sub" and e["team_id"]==t}
            if len(indices)>=2:
                ins,outs=direction_facts(g,t,box)
                if len(ins)==len(outs)>0:options.append((clock,t,indices))
    if not options:return None
    # Choose midpoint-ish clock to avoid systematically favoring starters.
    _,_,drop=min(options,key=lambda v:(abs(v[0]-600),v[0],v[1]))
    return [e for e in es if id(e) not in drop]

def describe(rows,es):
    c=collections.Counter()
    for tier in ("all","dual"):
        rr=[r for r in rows if tier=="all" or r[3]=="dual"]
        c[tier+"_seconds"]=sum(r-l for l,r,_,_ in rr)
        c[tier+"_intervals"]=len(rr)
        c[tier+"_games"]=bool(rr)
        c[tier+"_games_5min"]=c[tier+"_seconds"]>=300
        for e in es:
            if db(e) or pub.kind(e) in (None,"sub"):continue
            clock=sum(pub.elapsed(e))
            # Strictly inside both team intervals; never credit the boundary.
            if any(l<clock<r for l,r,_,_ in rr):c[tier+"_"+pub.kind(e)]+=1
    return c

def run(root,canonical):
    data=root/"data";cache=data/"advanced_2027_verified_games";side=data/"advanced_2027_recovery_v2"
    meta=stage.read(data/"advanced_2027_recovery_v2_summary.json")
    doc=stage.read(canonical);roles=stage.read(data/"roster_2027_advanced.json")
    assert stage.sha(canonical)==meta["rosterSha256"] and doc["teams"]==roles["teams"]
    logs,day=stage.factual(root,roles["teams"]);assert day==meta["through"]
    bf=data/"advanced_2027_player_box.csv.gz";assert stage.sha(bf)==meta["boxFileSha256"]
    boxes=pub.load_box(bf);roster=stage.roster_map(doc)
    clean=collections.Counter();masked=collections.Counter();excluded=collections.Counter();hold=collections.Counter()
    n=0;controls=0;challenges=0;baseline=collections.Counter()
    sampled=0;reference_holds=collections.Counter()
    for f in sorted((data/"advanced_2027_pbp/games").glob("*.csv.gz")):
        gid=f.name[:-7];p=cache/(gid+".json");old=stage.read(p) if p.exists() else {}
        sp=side/(gid+".json.gz");r=read_game(sp) if sp.exists() else None
        if r:
            assert r["rawSha256"]==stage.sha(f) and r["originalBoxSha256"]==stage.digest(boxes[gid])
            assert r["strictCacheSha256"]==(stage.sha(p) if p.exists() else None)
        strict=old.get("lineup") is not None
        pos=strict or bool(r and r.get("positions"))
        baseline["source"]+=1;baseline["positions"]+=pos
        if pos and not strict:continue
        if not pos:n+=1
        if gid not in boxes:hold["missing_box"]+=1;continue
        es=pub.read_csv(f);box=boxes[gid]
        if any(pub.elapsed(e) is None for e in es):hold["clock"]+=1;continue
        if strict:
            # Deterministic representative subset of strict games. Full
            # reference reconstruction tested against cached player minutes.
            if int(gid)%5:continue
            sampled+=1
            try:
                ref=truth(es,box)
            except (ValueError,KeyError) as exc:
                reference_holds[str(exc) if isinstance(exc,ValueError) else "reference_identity"]+=1
                continue
            reconstructed=collections.Counter()
            for l,u,ss,_ in ref:
                for players in ss:
                    for pid in players:reconstructed[pid]+=(u-l)/60
            if set(reconstructed)-set(old["lineup"]) or any(abs(reconstructed[pid]-v["stats"]["on"]["minutes"])>=.001 for pid,v in old["lineup"].items()):
                reference_holds["reference_cached_minutes_mismatch"]+=1
                continue
            rows=candidate(es,box);clean.update(describe(rows,es));clean.update({"reference_"+k:v for k,v in compare(rows,ref).items()})
            controls+=1
            hidden=hide_batch(es,box)
            if hidden is not None:
                rows=candidate(hidden,box);masked.update(describe(rows,hidden));masked.update({"reference_"+k:v for k,v in compare(rows,ref).items()})
                challenges+=1
            continue
        es,box,fix=core.prepare(gid,es,box,roster,logs)
        rows=candidate(es,box);excluded.update(describe(rows,es))
        if not rows:hold["no_local_anchor"]+=1
    assert baseline["source"]==2336 and baseline["positions"]==2077 and n==259
    assert controls>100 and challenges>50
    assert sampled==controls+sum(reference_holds.values())
    return dict(through=day,excludedGames=n,strictSampled=sampled,strictControls=controls,
        strictReferenceHolds=dict(reference_holds),hiddenSubstitutionChallenges=challenges,
        excludedCandidates=dict(excluded),strictReference=dict(clean),hiddenSubstitutionReference=dict(masked),
        candidateHolds=dict(hold),qualification="diagnostic_only_no_new_verified_stints",
        productionWrites=False)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","roster","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();r=run(a.root,a.roster);a.out.write_text(json.dumps(r,indent=2,sort_keys=True))
    print("PBP_V3_PARTIAL_LINEUPS="+json.dumps(r,sort_keys=True),flush=True)
