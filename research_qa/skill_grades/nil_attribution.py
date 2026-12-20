"""Fixed V5.9 replay. Only use trusted local research pickles."""
from nil_v58 import features,load,Path,np,pd,BASE,DETAIL,fit,sys
from nil_v59 import update
from math import comb

def pairs(root):
    state={}
    last={}
    before=[]
    after=[]
    for n,d in enumerate(['snap16','snap17','snap18','sw','coverage20'],16):
        x=pd.read_pickle(root/f'fixed592026-12-{n}')
        logs=root/d/'public/portal_game_logs_2027'
        f=features(logs,2027,load(logs/'manifest.json')['latestGameDate'])[0]
        z=f[DETAIL].join(x[['market','opening','history','reliability','weight58','current','stock']]).loc[x.index]
        state,a=update(x,state)
        for i,r in a.iterrows():
            if r.reason=='held':continue
            if r.reason=='played':
                old=last[i]
                assert old.market==r.value-r.delta
                before.append(old)
                after.append(z.loc[i])
            last[i]=z.loc[i].copy()
            last[i]['market']=r.value
    return pd.DataFrame(before),pd.DataFrame(after)

def explain(root,a,b):
    assert a.index.equals(b.index)
    train=features(root/'past',2026,'2025-12-16')[0]
    v=load(root/'sw/public/stock_watch/v4_preseason_2027_candidate.json')['byESPNId']
    train=train.loc[train.index.isin(v)].copy()
    train['label']=np.log(train.index.map(v).astype(float))
    role=['start','min','mpg','gp','availability']
    opp=['schedule','oppO','oppD','hardShare','hardLift']
    columns=[c for c in DETAIL if c not in role+opp+['strength']]
    groups=[columns,role,['strength'],opp]
    hybrids=[]
    for mask in range(16):
        f=a[DETAIL].copy()
        for j,g in enumerate(groups):
            if mask>>j&1:f[g]=b[g].values
        hybrids.append(f)
    test=pd.concat(hybrids)
    pred=np.zeros(len(test))
    for j in range(5):
        tr=train[train.index.astype(int)%5!=j]
        sel=test.index.astype(int)%5==j
        if sel.any():
            for cols in [BASE,DETAIL]:
                pred[sel]+=fit(tr,test[sel],cols,'label')/2
    current=np.exp(pred.reshape(16,-1))
    values=[]
    for x in (a,b):
        anchor=(x.opening*(x.history.fillna(x.opening)/x.opening)**(.35*x.reliability.fillna(0))).values
        values.extend(np.clip(np.round(anchor*(current/anchor)**x.weight58.values),20000,20000000))
    assert np.allclose(current[0],a.current) and np.allclose(current[-1],b.current)
    release=values[0]-a.market
    assert (a.market[release!=0]==a.stock[release!=0]).all()
    assert np.array_equal(values[-1],b.market)
    result=pd.DataFrame(index=a.index)
    for j,name in enumerate(['production','role','team','opponent','blend']):
        result[name]=sum((values[m+2**j]-values[m])/(5*comb(4,m.bit_count()))
                         for m in range(32) if not m>>j&1)
    result["release"]=release
    delta=b.market-a.market
    assert np.allclose(result.sum(axis=1),delta)
    for cutoff in [0,250000,500000]:
        s=result[delta.abs()>=cutoff]
        print(cutoff,len(s),s.abs().idxmax(axis=1).value_counts().to_dict(),
              'context flips',int(((values[19]-a.market)*delta<0)[delta.abs()>=cutoff].sum()))
    # One-at-a-time sensitivity for the previously flagged example.
    if (a.index=='5060708').sum()==1:
        old,new=a.loc['5060708'],b.loc['5060708']
        f=pd.DataFrame([new]*len(DETAIL),index=DETAIL)
        for c in DETAIL:
            f.loc[c,c]=old[c]
        tr=train[train.index.astype(int)%5!=5060708%5]
        p=np.exp(sum(fit(tr,f,cols,'label') for cols in (BASE,DETAIL))/2)
        impact=new.market*(1-(p/new.current)**new.weight58)
        print('largest isolated sensitivities',pd.Series(impact,index=DETAIL).abs().nlargest(3).round().to_dict())
    return result.assign(delta=delta,context_fixed=values[19]-a.market)

if __name__=='__main__':
    root=Path(sys.argv[1])
    explain(root,*pairs(root))
