"""Read-only Possession Battle identification and denominator audit.
Compare two feasible whole-game allocations, never infer a unique allocation
from endpoints. Keep invariant events and ambiguous residual in separate
ledgers. No candidate is passed to the fitted production model here.
"""
import argparse,collections,json,sys
from pathlib import Path
import numpy as np
import phase2
import pbp_recovery_core as core
import pbp_recovery_stage as stage
import pbp_daily_hooks as hooks
import publish_2027_advanced as pub

def game_totals(logs,teams):
    totals=[]
    for t in teams:
        a=[r for (p,u),r in logs.items() if t==u]
        if not a or len({r[6] for r in a})!=1:raise ValueError("Invalid official score")
        row=[sum(r[j] for r in a) for j in (10,18,22,23,15)]
        if row[0]!=a[0][6]:raise ValueError("Official score mismatch")
        totals.append(row)
    return np.asarray(totals,dtype=float)

def scoring_ledger(entries,teams,tot):
    # Use the original model definition: points, FGA, FTA. No fabricated
    # possessions or extra shots; team totals stay exact even when lineups vary.
    fixed=np.zeros((2,3));unknown=np.zeros((2,3));n=0
    for e,states in entries:
        if pub.kind(e) not in ("shot","ft"):continue
        t=teams.index(e["team_id"]);s=pub.event_stats(e)
        v=[s.get(k,0) for k in ("pts","fga","fta")]
        if len(states)==1:fixed[t]+=v
        else:unknown[t]+=v;n+=1
    if not np.array_equal(fixed+unknown,tot[:,:3]):raise ValueError("Scoring ledger mismatch")
    return fixed,unknown,n

def decision_bounds(entries,teams,box):
    """Off/def rebound-decision exposure in the exact V2 prior definition.
    Includes team OREB/DREB classified by pub.kind just as the existing
    On/Off cache does, not the individual rebound model's narrower sample.
    """
    lo=collections.Counter();hi=collections.Counter();total=collections.Counter()
    for e,states in entries:
        k=pub.kind(e)
        if k not in ("oreb","dreb") or e["team_id"] not in teams:continue
        assert states and all(len(z[0])==len(z[1])==5 for z in states)
        t=e["team_id"];opp=next(u for u in teams if u!=t)
        offense,defense=(t,opp) if k=="oreb" else (opp,t)
        for side,team in (("off",offense),("def",defense)):
            ss=[set(z[teams.index(team)]) for z in states]
            lo.update((p,side) for p in set.intersection(*ss))
            hi.update((p,side) for p in set.union(*ss))
            total[side]+=5
    assert all(sum(v for (p,z),v in lo.items() if z==s)<=total[s]<=sum(v for (p,z),v in hi.items() if z==s) for s in ("off","def"))
    return lo,hi,total

def player_decisions(L,p):
    return tuple(L[p]["stats"]["on"][s]["oreb"]+L[p]["stats"]["on"][s]["dreb"] for s in ("off","def"))

def exact_decision_records(lo,hi,box,L,logs,ids):
    records={};uncertain=0
    for p,v in box.items():
        if v["minutes"]<=0:continue
        key=(p,v["team"])
        if key not in logs or p+":"+v["team"] not in ids:raise ValueError("Unmatched decision identity")
        if abs(float(logs[key][9])-v["minutes"])>1e-8:raise ValueError("Box minutes differ")
        lower=tuple(lo[p,s] for s in ("off","def"));upper=tuple(hi[p,s] for s in ("off","def"))
        actual=player_decisions(L,p)
        assert all(a<=b<=c for a,b,c in zip(lower,actual,upper))
        if lower==upper:records[ids[p+":"+v["team"]]]=(float(v["minutes"]),*lower)
        else:uncertain+=1
    return records,uncertain

def validate_endpoint(battle,rows,tot,n):
    ids,frac,contribution,target,pace,attempts=rows
    expected,epace,ey=battle.metrics(tot)
    assert ids.shape==(len(frac),10) and np.all(ids>=0) and np.all(ids<n)
    assert all(len(set(r))==10 for r in ids)
    assert np.allclose(attempts.sum(0),expected) and np.allclose(target,ey)
    assert np.isclose(pace,epace) and np.isclose(frac.sum(),1.)
    assert np.allclose(contribution.sum(0),target)
    q=(frac+attempts.sum(1)/attempts.sum())/2
    assert np.all(q>0) and np.isclose(q.sum(),1)
    exposure=np.bincount(ids.ravel(),weights=np.repeat(q,10),minlength=n)
    clock=np.bincount(ids.ravel(),weights=np.repeat(frac,10),minlength=n)
    signed=np.tile(np.repeat([1.,-1.],5),len(ids))
    effect=np.column_stack([np.bincount(ids.ravel(),weights=np.repeat(contribution[:,i],10)*signed,minlength=n) for i in range(2)])
    assert np.isclose(exposure.sum(),10) and np.isclose(clock.sum(),10)
    return exposure,clock,effect

def run(root,roster,model,battle_model,collect_exact=None):
    sys.path.insert(0,str(battle_model))
    import battle_data as battle
    audit=collections.Counter();reject=collections.Counter()
    unique=set();exactplayers=set();max_exposure=0.;max_effect=0.;max_eff=0.
    def collect(gid,es,entries,teams,box,ids,L,sh,roles,logs,pc):
        nonlocal max_exposure,max_effect,max_eff
        assert gid not in unique;unique.add(gid)
        try:
            tot=game_totals(logs,teams)
            fixed,unknown,n=scoring_ledger(entries,teams,tot)
            lo,hi,board=decision_bounds(entries,teams,box)
            exact,uncertain=exact_decision_records(lo,hi,box,L,logs,ids)
        except (ValueError,KeyError) as exc:
            reject[str(exc)]+=1;return
        audit["ledger_games"]+=1
        audit["exact_decision_player_games"]+=len(exact)
        audit["uncertain_decision_player_games"]+=uncertain
        audit["exact_decision_player_minutes"]+=sum(v[0] for v in exact.values())
        audit["exact_off_decisions"]+=sum(v[1] for v in exact.values())
        audit["exact_def_decisions"]+=sum(v[2] for v in exact.values())
        exactplayers.update(exact)
        for name,m in (("invariant",fixed),("ambiguous",unknown)):
            for j,k in enumerate(("points","fga","fta")):audit[name+"_"+k]+=int(m[:,j].sum())
        audit["ambiguous_scoring_events"]+=n
        audit["rebound_decision_games_all_players_exact"]+=uncertain==0
        # A complete exact input requires invariant scoring AND both decision
        # exposures. An endpoint agreement alone never proves identification.
        audit["fully_identified_input_games"]+=n==0 and uncertain==0
        if n==0:audit["scoring_lineups_exact_games"]+=1
        late_teams,late,amb,moved=phase2.enumerate_events(es,box,prefer_late=True)
        assert late_teams==teams
        ev=[e for e,_ in entries];alt=[e for e,_ in late]
        late_L,why=pub.lineup_game(gid,alt,box,sh,roles)
        if late_L is None:reject["late_replay_"+str(why)]+=1;return
        stage.clock_check(late_L,alt)
        for p in L:
            assert L[p]["positions"]==late_L[p]["positions"]
            assert L[p]["stats"]["on"]["minutes"]==late_L[p]["stats"]["on"]["minutes"]
            assert all(lo[p,s]<=v<=hi[p,s] for s,v in zip(("off","def"),player_decisions(late_L,p)))
        try:
            a=battle.replay(pub,ev,box,L,teams,ids,tot)
            b=battle.replay(pub,alt,box,late_L,teams,ids,tot)
        except (ValueError,KeyError,AssertionError,TypeError,IndexError) as exc:
            reject["pinned_replay_"+(str(exc) or type(exc).__name__)]+=1;return
        ea,ca,ya=validate_endpoint(battle,a,tot,len(ids))
        eb,cb,yb=validate_endpoint(battle,b,tot,len(ids))
        assert np.allclose(ca,cb)
        assert np.allclose(a[3],b[3])
        d=np.abs(ea-eb);dy=np.abs(ya-yb)
        if collect_exact is not None:
            collect_exact(gid,exact,logs)
        audit["endpoint_replay_games"]+=1
        audit["endpoint_exposure_changed_games"]+=bool(np.any(d>1e-10))
        audit["endpoint_effect_changed_games"]+=bool(np.any(dy>1e-10))
        audit["endpoint_exposure_changed_player_games"]+=int((d>1e-10).sum())
        audit["endpoint_effect_changed_player_games"]+=int(np.any(dy>1e-10,axis=1).sum())
        max_exposure=max(max_exposure,float(d.max()))
        max_eff=max(max_eff,float(dy[:,0].max()));max_effect=max(max_effect,float(dy[:,1].max()))
    phase=phase2.run(root,roster,model,collect_possession=collect)
    assert len(unique)==phase["possession_inputs_only"]["player_scoring_reconciled_games"]==131
    return dict(through=phase["through"],phase2_controls=phase["exact_v2_controls"],
        held_games=phase["possession_inputs_only"]["held_games"],scoring_reconciled_candidates=len(unique),
        audit=dict(audit),exact_decision_unique_players=len(exactplayers),rejectionReasons=dict(reject),
        endpointSensitivity=dict(maxPlayerGameExposureDifference=max_exposure,maxEfficiencyContributionDifference=max_eff,
            maxPossessionContributionDifference=max_effect,interpretation="two feasible endpoints, not exhaustive bounds"),
        productionWrites=False,modelScored=False,partialGamePublished=False)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","roster","model","battle-model","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();r=run(a.root,a.roster,a.model,a.battle_model);a.out.write_text(json.dumps(r,indent=2,sort_keys=True))
    print("PBP_V3_POSSESSION_AUDIT="+json.dumps(r,sort_keys=True),flush=True)
