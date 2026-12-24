"""Sensitivity to unqualified historical anchors. Other fitted terms held fixed."""
from impact_current import pd,np,Path,sys,verified,design,center,smooth,SCALE


def discount(h):
    return h.provisional.astype(float)*((18-h.mpg)/8).clip(0,1)


def alternatives(raw,m,h):
    delta = (h.clean-h.val).values*SCALE/2
    role=discount(h).values
    for name,w in [('rc1',0),('all',h.provisional.values),('role',role),('positive',role*(h.old.fillna(0).values>0)*(delta<0))]:
        yield name,smooth(center(raw+delta*w,m),m,120,1)


def history(root,day,index):
    h = pd.read_json(root/f'history{day}.json',dtype={'id':str}).set_index('id').loc[index]
    assert h.index.is_unique and h[['val','clean','mpg']].notna().all().all()
    return h


def run(root,current,inputs):
    data=verified(root)
    parts=[]
    for day,start,end in [('07','2026-12-09','2026-12-13'),('13','2026-12-14','2026-12-22')]:
        x=inputs[int(day)][0]
        h=history(root,day,x.index)
        test=data[data.date.between(start,end)]
        a,b,y,w=design(test,x.index)
        raw=x[['contextO','contextD']].values.T*SCALE
        results={'null':w*y*y}
        for key,(o,d) in alternatives(raw,x.minutes.values,h):
            p=a@o-b@d
            results[key]=w*(2*y*p-p*p)
        parts.append(pd.DataFrame(results).groupby(test.gameId.values).sum())
    t=pd.concat(parts)
    ix=np.random.default_rng(42).integers(len(t),size=(3000,len(t)))
    for key in ['rc1','all','role','positive']:
        boot=100*(t[key]-t.rc1).values[ix].sum(1)/t.null.values[ix].sum(1)
        print(key,np.round([*[100*g[key].sum()/g.null.sum() for g in parts+[t]],*np.quantile(boot,[.025,.975])],5))
    h=pd.read_json(current/'history00.json',dtype={'id':str}).set_index('id')
    site=pd.read_json(current/'v300.json',dtype={'id':str}).set_index('id').loc[h.index]
    import json
    rows=json.loads((current/'impact-shadow.json').read_text())['players']
    raw=pd.DataFrame({k.split(':')[0]:v[0][:2] for k,v in rows.items()})[h.index].values
    for key,z in alternatives(raw,site['min'].values,h):
        h[key]=z.sum(0)
    h['off'],h['defense']=z
    mask=discount(h)>0
    print('affected',mask.sum(),'high before/after',[(h.loc[mask,k]>=3).sum() for k in ['rc1','role','positive']])
    print(h.loc[site.team=='Kansas State Wildcats',['name','rc1','role','positive','off','defense']].sort_values('role',ascending=False).round(2).to_string(index=False))


if __name__=='__main__':
    from impact_teams import snapshots
    root,cur,past=map(Path,sys.argv[1:])
    run(root,cur,snapshots(root,past))
