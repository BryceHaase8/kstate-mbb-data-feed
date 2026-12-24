"""Isolate evidence paths and test a separate low-minute center adjustment."""
from impact_current import role_change,verified,design,smooth,center,SCALE,Path,sys,np,pd
from impact_history import history


def compare(root,inputs):
    data=verified(root)
    frames=[]
    for day,lo,hi in [('07','2026-12-09','2026-12-13'),('13','2026-12-14','2026-12-22')]:
        table=inputs[int(day)][0]
        h=history(root,day,table.index)
        m=table.minutes.values
        test=data[data.date.between(lo,hi)]
        a,b,y,w=design(test,table.index)
        raw=table[['contextO','contextD']].values.T*SCALE
        variants={'rc1':smooth(raw,m,120,1)}
        for field in ['resetScore','resetBox','clean']:
            variants[field]=smooth(center(raw+role_change(h,field),m),m,120,1)
        small=((h.pos=='C')&(h.mpg<18)).values
        base=variants['clean']
        # Diagnostic only. Test halving positive defense for a small-role center.
        variants['half']=base.copy()
        variants['half'][1]-=.5*small*np.maximum(0,base[1])
        exposure=b.power(2).T@w
        valid=small&(exposure>=10)
        print(day,'centers',small.sum(),'later eligible',valid.sum(),'affected',sum(small&(role_change(h)!=0)))
        results={'null':w*y*y}
        for k,(o,d) in variants.items():
            p=a@o-b@d
            results[k]=w*(2*y*p-p*p)
        frames.append(pd.DataFrame(results).groupby(test.gameId.values).sum())
    t=pd.concat(frames)
    assert t.index.is_unique
    ix=np.random.default_rng(42).integers(len(t),size=(3000,len(t)))
    for k in variants:
        diff=t[k]-t['clean' if k=='half' else 'rc1']
        boot=100*diff.values[ix].sum(1)/t.null.values[ix].sum(1)
        print(k,np.round([*[100*g[k].sum()/g.null.sum() for g in frames+[t]],*np.quantile(boot,[.025,.975])],5))


if __name__=='__main__':
    from impact_teams import snapshots
    root,archive=map(Path,sys.argv[1:])
    compare(root,snapshots(root,archive))
