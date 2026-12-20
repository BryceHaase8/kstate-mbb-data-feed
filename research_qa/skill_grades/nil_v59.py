"""Offline uncapped daily replay. No feed writes."""
from nil_v58 import (load,historical,previous,snapshots,season,price,signals,
                     project,games,Path,sys,pd,np)

def panels(past,stock,*dirs,train=None):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    h=historical(past,v)
    old=previous(past,2027)
    last=''
    for d,(day,x) in zip(dirs,snapshots(past,stock,dirs),strict=True):
        if day<=last: raise ValueError('Snapshots must increase')
        last=day
        logs=d/'public/portal_game_logs_2027'
        end=load(logs/'manifest.json')['latestGameDate']
        a=season(logs,'2026-10-01',end)
        x=x.join(a[['last','regular','total','production','gp','availability']]).join(old)
        out=project(signals(price(x,None),d,past,v,h,train),{})
        rows,_=games(logs,'2026-10-01',end)
        out['played']=[frozenset(r[1] for r in rows[i,t] if r[9]>0) for i,t in out.team.items()]
        yield day,out

def update(x,state):
    """Keep last seen appearance IDs even when a snapshot omits an athlete."""
    if not x.index.is_unique: raise ValueError('Duplicate athlete')
    state=state.copy()
    changes=[]
    for i,r in x.iterrows():
        old=state.get(i)
        seen=r.played
        value=int(r.market)
        reason='initial'
        if not r.active or r.source=='protected':
            reason='locked'
            value=int(r.stock)
        elif old is not None:
            if seen-old[0]:
                reason='played'
            else:
                reason='held'
                value=old[1]
        state[i]=(seen if old is None else seen|old[0],value)
        changes.append((i,reason,value,value-old[1] if old else 0,
                        int(r.market)-old[1] if old else 0))
    return state,pd.DataFrame(changes,columns=['id','reason','value','delta','raw_delta']).set_index('id')

def replay(frames):
    state={}
    days=[]
    for day,x in frames:
        state,a=update(x,state)
        assert not a.loc[a.reason=='held','delta'].any()
        assert a.loc[a.reason=='played','value'].equals(x.loc[a.reason=='played','market'])
        print(day,a.reason.value_counts().to_dict(), 'blocked drift',
              int(((a.reason=='held') & a.raw_delta.ne(0)).sum()))
        days.append(a.assign(day=day))
    all_days=pd.concat(days)
    moves=all_days.loc[all_days.reason=='played','delta']
    if len(moves):
        print('moves',moves.abs().quantile([.5,.95,1]).to_dict(),
              'over 500k',int((moves.abs()>500000).sum()),'range',moves.min(),moves.max())
    return all_days

if __name__=='__main__':
    from argparse import ArgumentParser
    from nil_v58 import features
    parser=ArgumentParser()
    parser.add_argument("--training-end",help="Fixed prior season cutoff YYYY-MM-DD")
    parser.add_argument("past",type=Path)
    parser.add_argument("stock",type=Path)
    parser.add_argument("dirs",type=Path,nargs="+")
    args=parser.parse_args()
    train=features(args.past,2026,args.training_end)[0] if args.training_end else None
    replay(panels(args.past,args.stock,*args.dirs,train=train))
