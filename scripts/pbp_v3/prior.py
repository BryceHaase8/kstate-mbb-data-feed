import numpy as np
import pbp_recovery_stage as stage
def augment(keys,games,decisions,records,official,day):
    ids={k:i for i,k in enumerate(keys)};assert len(ids)==len(keys)
    existing={str(g[1]) for g in games}
    used=set();extra=[]
    for gid,date,key,m,o,d in records:
        assert gid not in existing and (gid,key) not in used and key in ids
        assert date<=day and m>0 and o>=0 and d>=0 and int(o)==o and int(d)==d
        assert official.get((gid,key))==(date,m),("Official identity/minutes mismatch",gid,key)
        used.add((gid,key));extra.append([date,ids[key],m,o,d])
    a=np.asarray(extra,dtype=decisions.dtype).reshape(-1,5)
    assert a.ndim==2 and a.shape[1]==decisions.shape[1]==5
    result=np.concatenate((decisions,a))
    assert np.array_equal(result[:len(decisions)],decisions)
    return result

def guard_minutes(keys,baseline,expanded,current,day):
    """Preserve the exact published baseline; never increase legacy overages.
    Reject all new rows for a player if the entire proposed addition cannot
    fit within official current minutes. No fractional or arbitrary selection.
    """
    n=len(keys);tol=1e-7
    assert np.array_equal(expanded[:len(baseline)],baseline)
    assert current.shape==(n,) and np.isfinite(current).all() and np.all(current>=0)
    def minutes(rows):
        a=rows[rows[:,0]<=day]
        assert np.all(a[:,1]>=0) and np.all(a[:,1]<n) and np.all(a[:,1]==a[:,1].astype(int))
        assert np.all(a[:,2]>=0) and np.isfinite(a[:,2]).all()
        return np.bincount(a[:,1].astype(int),weights=a[:,2],minlength=n)
    old=minutes(baseline);proposed=minutes(expanded)
    bad=old>current+tol
    overflow=proposed>current+tol
    extra=expanded[len(baseline):]
    keep=~overflow[extra[:,1].astype(int)]
    retained=extra[keep];held=extra[~keep]
    result=np.concatenate((baseline,retained))
    after=minutes(result)
    assert np.array_equal(result[:len(baseline)],baseline)
    assert np.all(after<=np.maximum(old,current)+tol)
    assert np.all(np.abs(after[bad]-old[bad])<=tol)
    assert np.all(after[~bad]<=current[~bad]+tol)
    assert np.array_equal(retained[:,2:].sum(0)+held[:,2:].sum(0),extra[:,2:].sum(0))
    # Empty additions are legitimate.
    return result,dict(
        baselineOverCapPlayers=int(bad.sum()),
        baselineMaxOverCapMinutes=float(np.maximum(old-current,0).max()),
        proposedOverCapPlayers=int(overflow.sum()),
        candidatePlayersHeld=len(set(held[:,1].astype(int))),
        heldDecisionPlayerGames=len(held),
        heldMinutes=float(held[:,2].sum()),
        heldOffDecisions=int(held[:,3].sum()),
        heldDefDecisions=int(held[:,4].sum()),
        acceptedDecisionPlayerGames=len(retained),
        acceptedPlayers=len(set(retained[:,1].astype(int))),
        acceptedMinutes=float(retained[:,2].sum()),
        acceptedOffDecisions=int(retained[:,3].sum()),
        acceptedDefDecisions=int(retained[:,4].sum()),
        legacyOveragesNotIncreased=True)

def official_records(root,teams):
    names={v:str(k) for k,v in teams.items()};out={}
    for p in sorted((root/"public/portal_game_logs_2027").glob("games_*.json")):
        for i,rows in stage.read(p)["players"].items():
            for r in rows:
                t=names.get(r[3])
                if not t:continue
                k=(str(r[1]),str(i)+":"+t)
                assert k not in out
                out[k]=(int(r[2].replace("-","")),float(r[9]))
    return out

