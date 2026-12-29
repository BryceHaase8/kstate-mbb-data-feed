"""Pure per-player position coverage preservation; no source or staff edits."""
import math

def valid(row,limit):
    if not isinstance(row,list) or len(row)!=5:return False
    roles,total,box,games,known=row
    def num(v):return type(v) in (int,float) and math.isfinite(v) and v>=0
    return (isinstance(roles,list) and len(roles)==5 and all(num(x) for x in roles)
        and num(total) and num(box) and total>=10 and abs(sum(roles)-total)<=.002
        and total<=box+max(2,.04*box) and type(games)==int and 0<games<=limit
        and type(known) in (int,float) and known in (0,1))

def retain(baseline,candidate,limit):
    """Fallback only to an exact previously valid aggregate, never fabricate
    minutes or relax the existing cumulative minutes gate. An athlete with
    withheld expansion keeps the same per-player game count and denominator.
    """
    out=dict(candidate);held={}
    for p,old in baseline.items():
        if not valid(old,limit):
            raise ValueError("Invalid baseline position row: "+str(p))
        row=candidate.get(p)
        reason=None
        if row is None:reason="expanded_aggregate_missing"
        elif not valid(row,limit):reason="expanded_aggregate_invalid"
        elif (row[1]+.002<old[1] or row[2]+.002<old[2] or row[3]<old[3]
              or any(x+.002<y for x,y in zip(row[0],old[0]))):
            reason="expanded_coverage_regressed"
        if reason:
            out[p]=old;held[p]=reason
    for p,row in out.items():
        if not valid(row,limit):raise ValueError("Invalid candidate position row: "+str(p))
    assert set(baseline)<=set(out)
    return out,held
