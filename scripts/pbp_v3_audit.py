"""V3 phase 1: read-only national diagnostic, no new publication eligibility.

Candidate prefix observations are NOT verified stints: missing source
substitutions may predate the first detected conflict. Never export player
rows or use this diagnostic directly in a model. Preserve V2 evidence.
"""
import argparse,collections,gzip,json,re,sys
from pathlib import Path
import publish_2027_advanced as pub
import pbp_recovery_core as core
import pbp_recovery_stage as stage
from pbp_recovery_reader import read_game,metric_input

FIELDS=("fga","fgm","three_pa","three_pm")
def db(e):
    return bool(re.search(r"\bdead[\s-]*ball\b",str(e.get("type_text",""))+" "+str(e.get("text","")),re.I)) and "rebound" in (str(e.get("type_text",""))+" "+str(e.get("text",""))).lower()
def final_ft(e):
    if pub.kind(e)!="ft" or pub.make_status(e):return False
    text=e["text"].lower()
    if any(x in text for x in ("technical","flagrant","clear path")):return False
    m=re.search(r"\b([123])\s+of\s+([123])\b",text)
    return bool(m and m[1]==m[2])
def shot_diagnostic(es,box):
    counts=core.shot_counts(es,box)
    if counts is None:return "unknown_identity",0,0,0
    missing=0
    for p,r in box.items():
        target=[r[k] for k in FIELDS]
        if any(x is None for x in target):return "missing_box",0,0,0
        a=counts[p]
        if a[1]!=target[1] or a[3]!=target[3]:return "make_mismatch",0,0,0
        if a[0]-a[2]>target[0]-target[2] or a[2]>target[2]:return "extra_attempt",0,0,0
        missing+=target[0]-a[0]
    n=sum(v[0] for v in counts.values())
    frame=pub.coordinate_frame(es)
    mapped=sum(pub.court_candidate(x,y,frame) is not None for e in es if pub.kind(e)=="shot" for x,y in [(pub.number(e.get("coordinate_x")),pub.number(e.get("coordinate_y")))] if x is not None and y is not None)
    return ("missing_misses_only" if missing else "exact_shooting"),n,mapped,missing

def actor_ok(e,state,box):
    k=pub.kind(e);t=e.get("team_id","");a=e.get("athlete_id_1","");b=e.get("athlete_id_2","")
    if k is None or k=="sub":return True
    if t not in state:return False
    # Team events are not individual successes. Never invent a player.
    if a.isdigit() and (a not in box or box[a]["team"]!=t or a not in state[t]):return False
    if k in ("shot","ft") and not a.isdigit():return False
    if k=="shot" and pub.make_status(e) and b.isdigit() and (b not in state[t] or b==a):return False
    return True

def prefix(es,box):
    """Conservative candidate prefix anchored only to official starters.
    Stop at first unresolved group or period boundary; no inferred restart.
    No claim of completeness, score or position qualification."""
    teams=sorted({r["team"] for r in box.values()})
    ac={t:{p for p,r in box.items() if r["team"]==t and r["started"]} for t in teams}
    out=collections.Counter();minutes=collections.Counter();prev=0.
    if len(teams)!=2 or any(len(s)!=5 for s in ac.values()):return "starters",out,0.
    if any(pub.elapsed(e) is None for e in es):return "clock",out,0.
    why="period_boundary"
    for g in core.group_clock(core.ordered(es)):
        if int(g[0]["period_number"])!=1:break
        clock=sum(pub.elapsed(g[0]));delta=clock-prev
        if delta<0:why="clock";break
        # Use a trial state and group-local counters; drop the entire failing
        # clock batch, including its preceding interval, conservatively.
        trial={t:set(v) for t,v in ac.items()};counts=collections.Counter()
        valid=True
        for e in g:
            k=pub.kind(e)
            if k=="sub":
                if not core.apply_sub(trial,e,box):valid=False;why="substitution";break
            elif k:
                if any(len(v)!=5 for v in trial.values()) or not actor_ok(e,trial,box):valid=False;why="event_lineup";break
                if not db(e):counts[k]+=1
        if not valid:break
        if any(len(v)!=5 for v in trial.values()):why="unbalanced_batch";break
        added=minutes.copy()
        for t in teams:
            for p in ac[t]:added[p]+=delta/60
        if any(v>box[p]["minutes"]+max(1.75,.05*box[p]["minutes"]) for p,v in added.items()):
            why="box_minutes";break
        minutes=added;out.update(counts);ac=trial;prev=clock
    return why,out,prev/60

def deadball_counts(es):
    c=collections.Counter()
    # Only explicit dead-ball rebound labels; do not infer by missing actor.
    ordered=core.ordered(es)
    for i,e in enumerate(ordered):
        if not db(e):continue
        c["explicit_deadballs"]+=1
        c["classified_live_rebound_by_portal"]+=pub.kind(e) in ("oreb","dreb")
        c["numeric_actor"]+=str(e.get("athlete_id_1","")).isdigit()
        if not i:continue
        # Locate previous statistical shot/FT, with short elapsed time and same
        # period. Stop at any intervening shot, foul, turnover or rebound.
        for j in range(i-1,max(-1,i-12),-1):
            p=ordered[j]
            if p["period_number"]!=e["period_number"] or sum(pub.elapsed(e))-sum(pub.elapsed(p))>3:break
            k=pub.kind(p)
            if k is None or k=="sub":continue
            if (k=="shot" and not pub.make_status(p)) or final_ft(p):
                if p["team_id"] and e["team_id"] and p["team_id"]!=e["team_id"]:
                    label="missed_final_ft" if k=="ft" else "missed_field_goal"
                    c[label+"_opponent_deadball"]+=1
                    for nxt in ordered[i+1:i+25]:
                        if nxt["period_number"]!=e["period_number"]:break
                        if pub.kind(nxt) in ("shot","ft","tov"):
                            if nxt["team_id"]==e["team_id"]:c[label+"_next_offense_support"]+=1
                            break
            break
    return c

def run(root,canonical):
    data=root/"data";cache=data/"advanced_2027_verified_games";side=data/"advanced_2027_recovery_v2"
    meta=stage.read(data/"advanced_2027_recovery_v2_summary.json")
    rosterdoc=stage.read(canonical);assert stage.sha(canonical)==meta["rosterSha256"]
    rolesdoc=stage.read(data/"roster_2027_advanced.json");assert rolesdoc["teams"]==rosterdoc["teams"]
    logs,day=stage.factual(root,rolesdoc["teams"]);assert day==meta["through"]
    boxfile=data/"advanced_2027_player_box.csv.gz";assert stage.sha(boxfile)==meta["boxFileSha256"]
    boxes=pub.load_box(boxfile);roster=stage.roster_map(rosterdoc);roles=stage.roster_map(rolesdoc)
    metrics=collections.Counter();reasons=collections.Counter();shot=collections.Counter();prefix_counts=collections.Counter()
    dead=collections.Counter();dead_excluded=collections.Counter();ambig=collections.Counter();metric_held=collections.Counter()
    prefix_reasons=collections.Counter();pos_unavailable=0
    for f in sorted((data/"advanced_2027_pbp/games").glob("*.csv.gz")):
        gid=f.name[:-7];metrics["source"]+=1
        p=cache/(gid+".json");old=stage.read(p) if p.exists() else {}
        sp=side/(gid+".json.gz");r=read_game(sp) if sp.exists() else None
        if r:
            assert r["rawSha256"]==stage.sha(f) and r["originalBoxSha256"]==stage.digest(boxes[gid])
            assert r["strictCacheSha256"]==(stage.sha(p) if p.exists() else None)
            metrics["sidecars"]+=1
        has_shot=old.get("shots") is not None or bool(r and r.get("shots") is not None)
        has_line=old.get("lineup") is not None or bool(r and r.get("fullLineup") is not None)
        has_pos=old.get("lineup") is not None or bool(r and r.get("positions"))
        metrics["shots"]+=has_shot;metrics["onoff"]+=has_line;metrics["positions"]+=has_pos
        raw=pub.read_csv(f)
        if any(pub.elapsed(e) is None for e in raw):metrics["invalid_clock"]+=1;continue
        dc=deadball_counts(raw);dead.update(dc)
        if dc:metrics["games_with_deadball"]+=1
        if not has_line:dead_excluded.update(dc)
        if has_line and has_shot:continue
        if gid not in boxes:reasons["missing_box"]+=1;continue
        es,b,_=core.prepare(gid,raw,boxes[gid],roster,logs)
        if not has_shot:
            why,n,mapped,miss=shot_diagnostic(es,b);shot[why+"_games"]+=1
            if why in ("missing_misses_only","exact_shooting"):
                shot[why+"_attempts"]+=n;shot[why+"_mapped"]+=mapped;shot[why+"_missing"]+=miss
        if not has_line:
            if r and r.get("positions"):
                reasons["v2_ambiguous_event_lineup"]+=1
                ambig.update(r["ambiguity"])
                for k in ("rim","disruption","oreb","dreb","possession"):
                    if metric_input(r,k) is None:metric_held[k]+=1
                continue
            pos_unavailable+=1
            candidate,why=stage.recover(gid,raw,boxes[gid],old,roster,roles,logs)
            reasons[why or "candidate_without_full_lineup"]+=1
            reason,n,m=prefix(es,b);prefix_reasons[reason]+=1
            if m>=5:
                prefix_counts["games_at_least_5_minutes"]+=1
                prefix_counts["minutes"]+=m
                prefix_counts.update(n)
            if m>=10:prefix_counts["games_at_least_10_minutes"]+=1
            if m>=15:prefix_counts["games_at_least_15_minutes"]+=1
    assert metrics["source"]==meta["sourceGames"] and metrics["sidecars"]==meta["sidecarGames"]
    for k in ("shots","onoff","positions"):assert metrics[k]==meta["feeds"][k]["games"],(k,metrics[k],meta["feeds"][k]["games"])
    return dict(through=day,baseline=dict(metrics),remaining_onoff=metrics["source"]-metrics["onoff"],remaining_position=metrics["source"]-metrics["positions"],
        rejected_onoff_reasons=dict(reasons),shot_diagnostic=dict(shot),ambiguous_events=dict(ambig),metric_game_holds=dict(metric_held),
        explicit_deadball_all=dict(dead),explicit_deadball_excluded_onoff=dict(dead_excluded),prefix_diagnostic=dict(prefix_counts),prefix_stop_reasons=dict(prefix_reasons),
        position_unavailable_examined=pos_unavailable,qualification="diagnostic_only",productionWrites=False)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--roster",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    result=run(a.root,a.roster);a.out.write_text(json.dumps(result,indent=2,sort_keys=True));print("PBP_V3_PHASE1="+json.dumps(result,sort_keys=True),flush=True)
