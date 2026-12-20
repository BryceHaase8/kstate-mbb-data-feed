"""Replay development windows and compare against the same eligible V5.9 cohort."""
from nil_v60 import Path,sys,pd,load,features,predict,project,update,CTX,panels
from nil_v58 import games,box
from scipy.stats import spearmanr

def evaluate(past,stock,outcomes,dirs,frames):
    tr=features(past,2026,'2025-12-16')[0]
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    state={}
    context=pd.DataFrame(columns=CTX,dtype=float)
    moves=[]
    for d,(day,y) in zip(dirs,frames,strict=True):
        if day in ('2026-12-07','2026-12-13'):
            end=(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat()
            rs,ts=games(outcomes,day,end)
            b=y[y.team.isin(ts)]
            z=[box(rs[i,t],len(ts[t]))['production'] for i,t in b.team.items()]
            print(day,len(b),{c:round(float(spearmanr(b[c],z).statistic),4) for c in ['current','market']})
            continue
        logs=d/'public/portal_game_logs_2027'
        f=features(logs,2027,load(logs/'manifest.json')['latestGameDate'])[0]
        state,a=update(y,state)
        played=a.index[a.reason=='played']
        held=a.index[a.reason=='held']
        assert not a.loc[held,'delta'].any()
        print(day,len(played),len(held),round(a.value.sum()/y.stock.sum(),4))
        if len(played):
            alt=f.copy()
            alt.loc[played,CTX]=context.loc[played,CTX]
            fixed=project(y,*predict(tr,alt,v))
            a['fixed']=fixed.market-a.value+a.delta
            moves.append(a.loc[played])
        ix=a.index[a.reason!='held']
        context=pd.concat([context.drop(ix,errors='ignore'),f.loc[ix,CTX]])
    s=pd.concat(moves)
    print('updates',len(s),'absolute',s.delta.abs().quantile([.5,.95,1]).to_dict(),
          'context reversals',int((s.delta*s.fixed<0).sum()))
    for c in [250000,500000]:
        b=s[s.delta.abs()>=c]
        print(c,len(b),int((b.fixed.abs()>=c).sum()))
    return s

if __name__=='__main__':
    past,stock,outcomes,*dirs=map(Path,sys.argv[1:])
    evaluate(past,stock,outcomes,dirs,panels(past,stock,dirs))
