"""National stage compatibility test against exact phase-5 counts.
Uses real pinned consumer replay code, not substitute scoring formulas."""
import argparse, json, sys
from collections import Counter
from pathlib import Path
import numpy as np
import pbp_recovery_stage as s
from pbp_recovery_reader import read_game,metric_input
import publish_2027_advanced as pub

def main():
    p=argparse.ArgumentParser()
    for x in ("root","stage","roster","consumers"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();sys.path.insert(0,str(a.consumers.resolve()))
    import battle_data,rim_defense_data
    roster=s.read(a.roster)
    ids={str(r[0])+":"+str(r[2]):i for i,r in enumerate(roster["players"])}
    assert len(ids)==5595
    logs,_=s.factual(a.root,roster["teams"])
    counts=Counter();reasons=Counter()
    for f in sorted((a.stage/"data/advanced_2027_recovery_v2").glob("*.json.gz")):
        r=read_game(f);gid=r["gameId"]
        if not r["positions"]:continue
        gl=logs.get(gid,{})
        for metric in ("rim","disruption","oreb","dreb","possession"):
            x=metric_input(r,metric)
            if x is None:reasons[metric+":ambiguous_event"]+=1;continue
            es,box,L=x
            teams=sorted({v["team"] for v in box.values()})
            try:
                if metric=="possession":
                    totals=[]
                    for t in teams:
                        rr=[v for (_,team),v in gl.items() if team==t]
                        if not rr:raise ValueError("missing factual box")
                        tt=[sum(v[j] for v in rr) for j in (10,18,22,23,15)]
                        if tt[0]!=rr[0][6]:raise ValueError("score")
                        totals.append(tt)
                    battle_data.replay(pub,es,box,L,teams,ids,np.asarray(totals))
                else:
                    rows=rim_defense_data.replay(pub,es,box,L,ids,disruption=metric=="disruption",boards=True if metric=="oreb" else "defensive" if metric=="dreb" else False)
                    if isinstance(rows,str):reasons[metric+":"+rows]+=1;continue
                    if metric in ("oreb","dreb"):
                        j=23 if metric=="oreb" else 24
                        seen=Counter(int(row[-1]) for row in rows if row[-2]==1)
                        target={ids[p+":"+t]:int(v[j]) for (p,t),v in gl.items() if p+":"+t in ids and v[9]>0}
                        if any(target.get(i,0)!=seen[i] for i in set(target)|set(seen)):
                            reasons[metric+":individual_box_mismatch"]+=1;continue
                counts[metric]+=1
            except (ValueError,KeyError,AssertionError,TypeError,IndexError) as e:reasons[metric+":"+type(e).__name__]+=1
    expected={"rim":176,"disruption":170,"oreb":156,"dreb":153,"possession":81}
    print("STAGED_CONSUMERS="+json.dumps(dict(passed=dict(counts),rejected=dict(reasons),expected=expected),sort_keys=True),flush=True)
    assert dict(counts)==expected
if __name__=="__main__":main()
