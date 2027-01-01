"""Held-out partial lineup robustness study, not a qualification or publisher.
A complete five-player anchor is conditional on the observed source. Trim
unconfirmed edges rather than assign the entire substitution-bounded interval.
"""
import argparse,collections,json,itertools
from pathlib import Path
import publish_2027_advanced as pub
import pbp_recovery_core as core
import pbp_recovery_stage as stage
from pbp_recovery_reader import read_game
import partial_lineups as prior

def completion(edge,initial,observations,lineup,reverse=False):
    seen=set(initial)
    assert seen<=lineup
    if seen==lineup:return edge
    for clock,actors in sorted(observations,key=lambda r:r[0],reverse=reverse):
        seen.update(actors)
        assert seen<=lineup
        if seen==lineup:return clock
    return None

def confirmed_segments(es,box,team):
    """Trim dual intervals to first/last complete independent confirmation.
    At an incomplete/unknown sub batch, use no boundary membership evidence.
    Retain no period-to-period inferred membership.
    """
    teams={v["team"] for v in box.values()}
    if len(teams)!=2 or not es or any(pub.elapsed(e) is None for e in es):return []
    out=[]
    for period,g in itertools.groupby(core.ordered(es),key=lambda e:int(e["period_number"])):
        groups=core.group_clock(list(g))
        start=0 if period==1 else 1200 if period==2 else 2400+(period-3)*300
        end=start+(1200 if period<=2 else 300)
        left=start;observed=[];bad=False
        inbound={p for p,v in box.items() if v["team"]==team and v["started"]} if period==1 else set()
        if len(inbound)!=5:inbound=set()
        def close(right,outbound):
            if right<=left or bad:return
            mid=(left+right)/2
            left_obs=[(t,s) for t,s in observed if left<t<=mid]
            right_obs=[(t,s) for t,s in observed if mid<t<right]
            a=set(inbound);b=set(outbound)
            for _,s in left_obs:a.update(s)
            for _,s in right_obs:b.update(s)
            if a!=b or len(a)!=5:return
            if any(box[p]["minutes"]<=0 for p in a):return
            l=completion(left,inbound,left_obs,a)
            r=completion(right,outbound,right_obs,a,True)
            if l is not None and r is not None and l<r:
                out.append((l,r,frozenset(a),"dual"))
        for batch in groups:
            t=sum(pub.elapsed(batch[0]))
            subs=[e for e in batch if pub.kind(e)=="sub" and (e["team_id"]==team or e["team_id"] not in teams)]
            if subs:
                incoming,outgoing=prior.direction_facts(batch,team,box)
                # Require fully explicit balanced boundary transitions before
                # using entrants/departures as membership facts.
                if not (len(incoming)==len(outgoing)>0 and len(subs)==len(incoming)+len(outgoing)):
                    incoming=outgoing=set()
                close(t,outgoing)
                left=t;inbound=incoming;observed=[];bad=False
            else:
                a=prior.actors(batch,team,box)
                if a is None:bad=True
                else:observed.append((t,a))
        close(end,set())
    return out

def refined(es,box,old=None):
    teams=sorted({v["team"] for v in box.values()})
    if len(teams)!=2:return []
    old=prior.candidate(es,box) if old is None else old
    dual=[r for r in old if r[3]=="dual"]
    rows=prior.intersect(*(confirmed_segments(es,box,t) for t in teams))
    # Enforce a literal subset of the old dual evidence, with same identity.
    # No changes to the previously measured baseline, and no new minutes.
    result=[]
    for l,r,ss,_ in rows:
        for a,b,tt,_ in dual:
            x,y=max(l,a),min(r,b)
            if x<y:
                assert ss==tt,"Refined candidate differs from original identity"
                result.append((x,y,ss,"dual"))
    result.sort(key=lambda r:r[0])
    assert all(result[i][1]<=result[i+1][0] for i in range(len(result)-1))
    assert sum(r-l for l,r,_,_ in result)<=sum(r-l for l,r,_,_ in dual)+1e-7
    return result

def challenges(es,box):
    teams=sorted({v["team"] for v in box.values()})
    options=[]
    for batch in core.group_clock(core.ordered(es)):
        period=int(batch[0]["period_number"]);clock=sum(pub.elapsed(batch[0]))
        if period>2:continue
        for t in teams:
            sub=[e for e in batch if pub.kind(e)=="sub" and e["team_id"]==t]
            incoming,outgoing=prior.direction_facts(batch,t,box)
            if len(incoming)==len(outgoing)>0 and len(sub)==len(incoming)+len(outgoing):
                options.append((clock,t,sub))
    def near(t,clock):
        return min((x for x in options if x[1]==t),key=lambda x:(abs(x[0]-clock),x[0]),default=None)
    a=near(teams[0],600);b=near(teams[1],1800)
    if a:
        yield "single_direction",[e for e in es if id(e)!=id(a[2][0])]
        drop={id(e) for e in a[2]}
        yield "one_batch",[e for e in es if id(e) not in drop]
        if b:
            drop.update(id(e) for e in b[2])
            yield "opposing_batches",[e for e in es if id(e) not in drop]
        other=near(teams[0],1800)
        if other and other[0]!=a[0]:
            drop={id(e) for e in a[2]+other[2]}
            yield "same_team_two_batches",[e for e in es if id(e) not in drop]

def evaluate(rows,ref,es):
    c=prior.compare(rows,ref)
    desc=prior.describe(rows,es)
    return collections.Counter(seconds=c["dual_seconds"],incorrectSeconds=c["dual_incorrect_seconds"],
        intervals=desc["dual_intervals"],games=desc["dual_games"],
        gamesWithErrors=int(c["dual_incorrect_seconds"]>0),
        shots=desc["dual_shot"],rebounds=desc["dual_oreb"]+desc["dual_dreb"],
        turnovers=desc["dual_tov"])

def error_mechanism(rows,reference,removed,es):
    """Report aggregate evidence about the original false intervals only.
    Compare error time to whether hidden transitions were inside the interval
    and whether the incorrect interval touches an unconfirmed edge.
    """
    c=collections.Counter()
    for l,r,ss,tier in rows:
        if tier!="dual":continue
        wrong=[(max(l,a),min(r,b)) for a,b,tt,_ in reference if max(l,a)<min(r,b) and ss!=tt]
        if not wrong:continue
        bad=sum(b-a for a,b in wrong)
        c["intervals"]+=1;c["incorrectSeconds"]+=bad
        inside=any(l<=sum(pub.elapsed(e))<=r for e in removed)
        c["hiddenTransitionInsideIntervalSeconds"]+=bad if inside else 0
        c["wrongAtIntervalEdgeSeconds"]+=sum(b-a for a,b in wrong if a==l or b==r)
    return c

def run(root,canonical):
    data=root/"data";cache=data/"advanced_2027_verified_games";side=data/"advanced_2027_recovery_v2"
    meta=stage.read(data/"advanced_2027_recovery_v2_summary.json")
    doc=stage.read(canonical);roles=stage.read(data/"roster_2027_advanced.json")
    assert stage.sha(canonical)==meta["rosterSha256"] and doc["teams"]==roles["teams"]
    logs,day=stage.factual(root,roles["teams"]);assert day==meta["through"]
    bf=data/"advanced_2027_player_box.csv.gz";assert stage.sha(bf)==meta["boxFileSha256"]
    boxes=pub.load_box(bf);roster=stage.roster_map(doc)
    totals=collections.defaultdict(collections.Counter);samples=collections.Counter()
    holds=collections.Counter();mechanism=collections.Counter();excluded=collections.Counter()
    population=collections.Counter()
    def score(label,es,box,ref):
        old=prior.candidate(es,box);new=refined(es,box,old)
        totals[label+"_dual"].update(evaluate(old,ref,es))
        totals[label+"_refined"].update(evaluate(new,ref,es))
        samples[label]+=1
        return old,new
    for f in sorted((data/"advanced_2027_pbp/games").glob("*.csv.gz")):
        gid=f.name[:-7];p=cache/(gid+".json");old=stage.read(p) if p.exists() else {}
        sp=side/(gid+".json.gz");r=read_game(sp) if sp.exists() else None
        if r:
            assert r["rawSha256"]==stage.sha(f) and r["originalBoxSha256"]==stage.digest(boxes[gid])
            assert r["strictCacheSha256"]==(stage.sha(p) if p.exists() else None)
        strict=old.get("lineup") is not None
        pos=strict or bool(r and r.get("positions"))
        population["source"]+=1;population["positions"]+=pos
        if pos and not strict:continue
        if not pos:population["excluded"]+=1
        if gid not in boxes:holds["missing_box"]+=1;continue
        es=pub.read_csv(f);box=boxes[gid]
        if any(pub.elapsed(e) is None for e in es):holds["invalid_clock"]+=1;continue
        if not pos:
            es,box,_=core.prepare(gid,es,box,roster,logs)
            old=prior.candidate(es,box);new=refined(es,box,old)
            for k,v in prior.describe(old,es).items():
                if k.startswith("dual_"):excluded["prior_"+k]+=v
            for k,v in prior.describe(new,es).items():
                if k.startswith("dual_"):excluded["refined_"+k]+=v
            continue
        # Original development controls: reproduce original challenge exactly.
        # Held-out controls: disjoint game IDs, fixed independently of results.
        fold=int(gid)%5
        if fold not in (0,1,2):continue
        label="development" if fold==0 else "heldout"
        samples[label+"_sampled"]+=1
        try:ref=prior.truth(es,box)
        except (ValueError,KeyError):
            holds[label+"_reference_replay"]+=1;continue
        minutes=collections.Counter()
        for l,u,ss,_ in ref:
            for players in ss:
                for pid in players:minutes[pid]+=(u-l)/60
        if set(minutes)-set(old["lineup"]) or any(abs(minutes[pid]-v["stats"]["on"]["minutes"])>=.001 for pid,v in old["lineup"].items()):
            holds[label+"_reference_minutes"]+=1;continue
        if fold==0:
            masked=prior.hide_batch(es,box)
            if masked is None:continue
            rows,new=score("development_original_mask",masked,box,ref)
            retained={id(e) for e in masked};removed=[e for e in es if id(e) not in retained]
            mechanism.update(error_mechanism(rows,ref,removed,masked))
            mechanism["incorrectSecondsAfterTrim"]+=prior.compare(new,ref)["dual_incorrect_seconds"]
        else:
            score("heldout_intact",es,box,ref)
            for name,masked in challenges(es,box):score("heldout_"+name,masked,box,ref)
    assert population=={"source":2336,"positions":2077,"excluded":259}
    assert samples["development_original_mask"]==361
    assert totals["development_original_mask_dual"]["incorrectSeconds"]==26
    assert totals["development_original_mask_dual"]["seconds"]==18761
    assert mechanism["incorrectSeconds"]==26
    assert excluded["prior_dual_seconds"]==13430 and excluded["prior_dual_games"]==52
    for name in ("intact","single_direction","one_batch","opposing_batches","same_team_two_batches"):
        assert samples["heldout_"+name]>100
    return dict(through=day,population=dict(population),samples=dict(samples),referenceHolds=dict(holds),
        originalErrorMechanism=dict(mechanism),challengeResults={k:dict(v) for k,v in totals.items()},
        excludedCandidates=dict(excluded),qualification="diagnostic_only",productionWrites=False)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","roster","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();r=run(a.root,a.roster);a.out.write_text(json.dumps(r,indent=2,sort_keys=True))
    print("PBP_V3_LINEUP_ROBUSTNESS="+json.dumps(r,sort_keys=True),flush=True)
