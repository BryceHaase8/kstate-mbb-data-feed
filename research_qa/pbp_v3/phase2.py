"""V3 phase 2. Exact same-clock feasible-state replay on V2 clock-qualified games.
Research only: no public feeds, grades, or model coefficients are written.
The constraints are V2's source ordering assumptions, not proof of unseen
substitutions. No expansion of full-game possession or On/Off eligibility.
"""
import argparse,collections,json,sys
from pathlib import Path
import publish_2027_advanced as pub
import pbp_recovery_core as core
import pbp_recovery_stage as stage
from pbp_recovery_reader import read_game,metric_input,REQUIRED

def enumerate_events(es,box,prefer_late=False):
    """Return representative event order plus every feasible lineup per event.
    Preserve already-valid source placements, all substitution order and all
    event order, as in V2. Use dynamic reachability in both directions.
    """
    teams=sorted({r["team"] for r in box.values()})
    active={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    assert len(teams)==2 and all(len(s)==5 for s in active.values())
    out=[];ambiguity=collections.Counter();moved=0
    for group in core.group_clock(core.ordered(es)):
        states=[tuple(frozenset(active[t]) for t in teams)]
        subs=[];other=[]
        for e in group:
            if pub.kind(e)=="sub":
                assert core.apply_sub(active,e,box)
                subs.append(e);states.append(tuple(frozenset(active[t]) for t in teams))
            else:other.append((len(subs),e))
        valid=[len(s[0])==len(s[1])==5 for s in states]
        assert valid[-1]
        options=[];bad=[]
        for p,e in other:
            k=pub.kind(e)
            if not core.stats(e) or e["team_id"] not in teams:
                choices=set(range(len(states)))
            elif valid[p]:choices={p}
            else:
                bad.append(len(options))
                actors=[e["athlete_id_1"]] if e.get("athlete_id_1") in box else []
                if k=="shot" and pub.make_status(e) and e.get("athlete_id_2") in box:actors.append(e["athlete_id_2"])
                choices={q for q,s in enumerate(states) if valid[q] and all(a in s[teams.index(box[a]["team"])] for a in actors)}
            assert choices
            options.append(choices)
        if not bad:
            # Preserve exact source order for already balanced event groups.
            p=0
            for e in group:
                if pub.kind(e)=="sub":p+=1;out.append((e,None))
                else:out.append((e,(states[p],)))
            continue
        reachable=[set() for _ in options];previous={0}
        for i,choices in enumerate(options):
            reachable[i]={q for q in choices if any(p<=q for p in previous)}
            assert reachable[i];previous=reachable[i]
        backward=[set() for _ in options];following={len(states)-1}
        for i in reversed(range(len(options))):
            backward[i]={q for q in options[i] if any(q<=p for p in following)}
            assert backward[i];following=backward[i]
        bins=collections.defaultdict(list);lo=0
        for i,(_,e) in enumerate(other):
            possible=reachable[i]&backward[i]
            variants=tuple(sorted({states[q] for q in possible},key=lambda v:tuple(tuple(sorted(s)) for s in v)))
            assert variants
            if i in bad and len(variants)>1:ambiguity[pub.kind(e)]+=1
            q=(max if prefer_late else min)(p for p in possible if p>=lo)
            bins[q].append((e,variants));lo=q
        moved+=len(bad)
        for q in range(len(states)):
            out.extend(bins[q])
            if q<len(subs):out.append((subs[q],None))
    return teams,out,dict(ambiguity),moved

def row_for(e,state,teams,box,ids,frame,metric):
    k=pub.kind(e);t=e["team_id"];a=e["athlete_id_1"];b=e["athlete_id_2"]
    boards=metric in ("oreb","dreb")
    if boards:
        if k not in ("oreb","dreb") or t not in teams or not a.isdigit():return None
    elif k!="shot" and not (metric=="disruption" and k=="tov" and t in teams):return None
    assert t in teams and all(len(s)==5 for s in state)
    active=dict(zip(teams,state));opp=next(u for u in teams if u!=t)
    if k=="shot" or boards:
        assert a in active[t] and box[a]["team"]==t
    if k=="shot" and pub.make_status(e) and b.isdigit():
        assert b in active[t] and b!=a
    if boards:
        offense,defense=(t,opp) if k=="oreb" else (opp,t)
        sides=(defense,offense) if metric=="dreb" else (offense,defense)
        tail=[int(k==metric),ids[a+":"+t]]
    else:
        sides=(opp,t)
        if metric=="disruption":tail=[int(k=="tov"),0]
        else:
            a0=pub.event_stats(e,frame)
            assert any(a0.get(z+"A") for z in ("rim","paint","mid","corner","above","deep"))
            tail=[a0.get("rimA",0),a0.get("rimM",0)]
    line=[ids[p+":"+u] for u in sides for p in sorted(active[u])]
    assert len(line)==len(set(line))==10
    return tuple(line+tail)

def event_rows(entries,teams,box,ids,frame,metric):
    """Reconstruct the chosen V2 rows and drop only non-invariant model rows.
    If any state/identity is invalid, reject the candidate for this metric.
    """
    active={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    all_rows=[];kept=[];removed=[]
    for e,variants in entries:
        if pub.kind(e)=="sub":
            assert core.apply_sub(active,e,box);continue
        rep=tuple(frozenset(active[t]) for t in teams)
        row=row_for(e,rep,teams,box,ids,frame,metric)
        if row is None:continue
        assert rep in variants
        outcomes={row_for(e,v,teams,box,ids,frame,metric) for v in variants}
        all_rows.append(row)
        (kept if outcomes=={row} else removed).append(row)
    return all_rows,kept,removed

def board_exact(rows,logs,ids,metric):
    j=23 if metric=="oreb" else 24
    wins=collections.Counter(r[-1] for r in rows if r[-2]==1)
    target={ids[p+":"+t]:int(v[j]) for (p,t),v in logs.items() if p+":"+t in ids and v[9]>0}
    return all(wins[i]==target.get(i,0) for i in set(wins)|set(target))

def totals(rows,metric):
    return {"events":len(rows),"outcome":sum(r[-2] for r in rows),
            "made_rim":sum(r[-1] for r in rows) if metric=="rim" else 0}

def possession_diagnostic(entries,teams,box,logs):
    """Count invariant input events, NOT valid Possession Battle model rows.
    Existing model depends on full-game exact scoring and exposure.
    """
    actual=collections.defaultdict(collections.Counter)
    counts=collections.Counter()
    for e,v in entries:
        k=pub.kind(e)
        if k not in ("shot","ft","oreb","dreb"):continue
        t=e["team_id"];a=e["athlete_id_1"]
        assert t in teams
        if k in ("shot","ft"):
            assert a in box and box[a]["team"]==t
            stats=pub.event_stats(e);actual[(a,t)].update(stats)
            assert all(a in z[teams.index(t)] for z in v)
        else:stats={k:1}
        label="invariant" if len(v)==1 else "ambiguous"
        counts[label+"_"+k]+=1
        for f in ("pts","fga","fta"):counts[label+"_"+f]+=stats.get(f,0)
    for key in set(actual)|set(logs):
        if key not in logs:raise ValueError("unmatched scorer")
        g=logs[key];a=actual[key]
        if any(a[f]!=g[j] for f,j in (("pts",10),("fgm",17),("fga",18),("threeM",19),("threeA",20),("ftm",21),("fta",22))):
            raise ValueError("player scoring disagreement")
    return counts

def run(root,canonical,model,collect=None,collect_partial=None,collect_possession=None):
    sys.path.insert(0,str(model))
    import rim_defense_data as source
    data=root/"data";cache=data/"advanced_2027_verified_games";side=data/"advanced_2027_recovery_v2"
    meta=stage.read(data/"advanced_2027_recovery_v2_summary.json")
    assert stage.sha(canonical)==meta["rosterSha256"]
    rosterdoc=stage.read(canonical);rolesdoc=stage.read(data/"roster_2027_advanced.json")
    assert rosterdoc["teams"]==rolesdoc["teams"]
    logs,day=stage.factual(root,rolesdoc["teams"]);assert day==meta["through"]
    boxfile=data/"advanced_2027_player_box.csv.gz";assert stage.sha(boxfile)==meta["boxFileSha256"]
    boxes=pub.load_box(boxfile);roster=stage.roster_map(rosterdoc);roles=stage.roster_map(rolesdoc)
    ids={str(p[0])+":"+str(p[2]):i for i,p in enumerate(rosterdoc["players"])}
    assert len(ids)==len(rosterdoc["players"])
    metrics={k:collections.Counter() for k in ("rim","disruption","oreb","dreb")}
    poss=collections.Counter();ambiguity=collections.Counter();seen=0;controls=0
    for p in sorted(side.glob("*.json.gz")):
        r=read_game(p)
        if not r["positions"] or not r["ambiguity"]:continue
        gid=r["gameId"];seen+=1
        rawfile=data/"advanced_2027_pbp/games"/(gid+".csv.gz");strict=cache/(gid+".json")
        assert stage.sha(rawfile)==r["rawSha256"] and stage.digest(boxes[gid])==r["originalBoxSha256"]
        assert r["strictCacheSha256"]==(stage.sha(strict) if strict.exists() else None)
        old=stage.read(strict) if strict.exists() else {}
        assert old.get("lineup") is None and r.get("fullLineup") is None
        es,box,fix=core.prepare(gid,pub.read_csv(rawfile),boxes[gid],roster,logs)
        assert box==r["replay"]["box"] and fix==r["corrections"]
        teams,entries,amb,moved=enumerate_events(es,box)
        representative=[e for e,_ in entries]
        assert representative==r["replay"]["events"] and amb==r["ambiguity"] and moved==r["movedEvents"],gid
        L=r["replay"]["provisionalLineup"];stage.clock_check(L,representative)
        sh,why=core.shot_candidate(gid,es,box,old,boxes[gid],fix);assert sh is not None
        reproduced,why=pub.lineup_game(gid,representative,box,sh,roles)
        assert reproduced==L,(gid,why)
        controls+=1;ambiguity.update(amb)
        frame=pub.coordinate_frame(representative)
        for metric,c in metrics.items():
            held=metric_input(r,metric) is None
            label="held" if held else "v2_allowed"
            c[label+"_games"]+=1
            boards=True if metric=="oreb" else "defensive" if metric=="dreb" else False
            ref=source.replay(pub,representative,box,L,ids,metric=="disruption",boards)
            if isinstance(ref,str):
                c[label+"_original_replay_reject_"+ref]+=1;continue
            if boards and not board_exact(ref,logs.get(gid,{}),ids,metric):
                c[label+"_original_replay_reject_board_box"]+=1;continue
            try:all_rows,kept,dropped=event_rows(entries,teams,box,ids,frame,metric)
            except (AssertionError,KeyError,ValueError):
                c[label+"_candidate_actor_or_state_reject"]+=1;continue
            assert all_rows==list(map(tuple,ref)),(gid,metric,"pinned row mismatch")
            c[label+"_exact_replay_games"]+=1
            if not held:
                assert not dropped,(gid,metric,"V2 accepted rows changed")
                c["v2_exact_rows"]+=len(kept);continue
            for name,rows in (("all",all_rows),("kept",kept),("dropped",dropped)):
                for field,value in totals(rows,metric).items():c[name+"_"+field]+=value
            if not kept:continue
            if collect is not None and (not boards or not dropped):
                collect(metric,gid,kept,logs[gid])
            c["candidate_games"]+=1
            # The current board model has all-game box fallback; partial
            # opportunities cannot be used as a full game even if wins match.
            if not dropped:c["complete_row_games"]+=1
            elif boards:
                if collect_partial is not None:
                    collect_partial(metric,gid,entries,teams,box,ids,frame,all_rows,kept,logs[gid])
                c["partial_board_games_need_denominator_model"]+=1
                if not board_exact(kept,logs.get(gid,{}),ids,metric):c["partial_board_games_missing_wins"]+=1
            else:c["partial_event_games"]+=1
        if metric_input(r,"possession") is None:
            poss["held_games"]+=1
            try:pc=possession_diagnostic(entries,teams,box,logs.get(gid,{}))
            except (ValueError,AssertionError,KeyError):poss["player_scoring_reject"]+=1;continue
            poss["player_scoring_reconciled_games"]+=1;poss.update(pc)
            if collect_possession is not None:
                collect_possession(gid,es,entries,teams,box,ids,L,sh,roles,logs[gid],pc)
    assert seen==controls==163 and dict(ambiguity)=={"blk":2,"dreb":14,"ft":147,"oreb":7,"pf":35,"shot":12,"stl":1,"tov":7}
    for k,n in {"rim":12,"disruption":19,"oreb":29,"dreb":29}.items():assert metrics[k]["held_games"]==n
    assert poss["held_games"]==136
    return dict(through=day,clock_qualified_games=seen,exact_v2_controls=controls,ambiguity=dict(ambiguity),
                defense={k:dict(v) for k,v in metrics.items()},possession_inputs_only=dict(poss),
                productionWrites=False,qualification="shadow_candidates_not_model_certified")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","roster","model","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();result=run(a.root,a.roster,a.model);a.out.write_text(json.dumps(result,indent=2,sort_keys=True))
    print("PBP_V3_PHASE2="+json.dumps(result,sort_keys=True),flush=True)
