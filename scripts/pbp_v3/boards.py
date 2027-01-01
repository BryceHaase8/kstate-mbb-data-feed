"""Research-only per-player rebound opportunity bounds on V2-qualified clocks.
Retain official wins. Replace estimated opportunities only for independently
invariant player-game counts; report uncertainty bounds for the other counts.
Never pass partial games into the existing all-game reconciliation path.
"""
import argparse,collections,importlib,json,os,shutil,sys
from pathlib import Path
import numpy as np
from . import phase2
import pbp_daily_hooks as hooks
import pbp_recovery_stage as stage

def opportunity_bounds(entries,teams,box,ids,frame,metric,representative):
    lo,hi=collections.Counter(),collections.Counter()
    rep=collections.Counter(p for r in representative for p in r[:5])
    count=0;uncertain=0
    for e,variants in entries:
        if variants is None:continue
        rows={phase2.row_for(e,v,teams,box,ids,frame,metric) for v in variants}
        if rows=={None}:continue
        assert None not in rows
        # Same rebound result and credited player in every valid state.
        assert len({r[-2:] for r in rows})==1
        sides=[set(r[:5]) for r in rows]
        must=set.intersection(*sides);may=set.union(*sides)
        lo.update(must);hi.update(may);count+=1
        uncertain+=must!=may
    assert count==len(representative)
    assert sum(lo.values())<=5*count<=sum(hi.values())
    assert all(lo[p]<=rep[p]<=hi[p] for p in lo.keys()|hi.keys()|rep.keys())
    return lo,hi,count,uncertain

def dated_rows(gid,rows,logs):
    dates={g[2] for g in logs.values()}
    assert len(dates)==1,"Game date mismatch"
    day=int(next(iter(dates)).replace("-",""))
    return [[day,int(gid),*r] for r in rows]

def records_for_game(metric,gid,entries,teams,box,ids,frame,all_rows,kept,logs):
    lo,hi,count,uncertain=opportunity_bounds(entries,teams,box,ids,frame,metric,all_rows)
    assert phase2.board_exact(all_rows,logs,ids,metric)
    wins=collections.Counter(r[-1] for r in all_rows if r[-2]==1)
    date={v[2] for v in logs.values()};assert len(date)==1
    day=int(date.pop().replace("-",""));j=23 if metric=="oreb" else 24
    out={}
    for (p,t),v in logs.items():
        key=p+":"+t
        if v[9]<=0:
            assert not (key in ids and (hi[ids[key]] or wins[ids[key]]))
            continue
        if key not in ids:
            raise ValueError("Unmatched positive-minute identity")
        i=ids[key]
        n,y=int(lo[i]),int(v[j]);upper=int(hi[i])
        assert y==wins[i] and 0<=y<=n<=upper
        out[(int(gid),i)]=(day,float(v[9]),y,n,upper)
    assert set(lo)|set(hi)|set(wins)<= {i for _,i in out}
    return out,dict(events=count,retainedFullLineupRows=len(kept),uncertainSideEvents=uncertain)

def replace_fallback(data,totals,records,mode,day):
    """Modify only private sufficient statistics; leave factual logs untouched.
    Exact mode never assigns a point estimate to a non-invariant denominator.
    Bounds modes replace all eligible fallback with lower/upper counts, to
    quantify identification uncertainty (marginal, not simultaneous lineups).
    """
    if mode not in ("exact","lower","upper"):raise ValueError("Invalid mode")
    keys,_,logs,events,_=data
    n=len(keys);t={k:v.copy() for k,v in totals.items()}
    present=set(int(x) for x in events[events[:,0]<=day,1])
    lookup={(int(g),int(i)):(int(d),float(m),int(w)) for d,i,m,w,g in logs if d<=day and int(g) not in present}
    selected=0;exact=0;replaced_min=0.;replaced_wins=0;uncertain=0
    for key,(date,minutes,wins,lo,hi) in records.items():
        g,i=key
        assert g not in present and 0<=i<n and 0<=wins<=lo<=hi
        if date>day:continue
        assert lookup.get(key)==(date,minutes,wins),("Fallback identity mismatch",key)
        if lo!=hi:
            uncertain+=1
            if mode=="exact":continue
        else:exact+=1
        chance=hi if mode=="upper" else lo
        t["extraMin"][i]-=minutes;t["extraWins"][i]-=wins
        t["chances"][i]+=chance;t["wins"][i]+=wins
        selected+=1;replaced_min+=minutes;replaced_wins+=wins
    assert np.min(t["extraMin"])>=-1e-7 and np.min(t["extraWins"])>=0
    t["extraMin"]=np.maximum(t["extraMin"],0)
    assert np.array_equal(t["wins"]+t["extraWins"],totals["wins"]+totals["extraWins"])
    assert np.array_equal(t["boards"],totals["boards"]) and np.array_equal(t["minutes"],totals["minutes"])
    return t,dict(playerGames=selected,exactPlayerGames=exact,uncertainPlayerGames=uncertain,
                  replacedBoxMinutes=round(replaced_min,3),replacedBoxWins=replaced_wins)

def grade_array(shared,t,fit):
    return np.rint(np.interp(shared.centered(t,fit["base"]),fit["knots"],[0,1,20,40,55,70,85,95,99,100])).astype(int)

