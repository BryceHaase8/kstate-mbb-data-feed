"""Reconstruct the four original snapshots without fitting on holdout outcomes."""
import hashlib
from nil_stage import (Path,load,prepare,predict,panel,carry,calibrate,adjust,check,
                       np,pd,games,box,rankdata,zscore,gain,sys)

PRICES=['stock','neutral','candidate']
FINGERPRINT='bbf7f9c7a3f040e98dc4ec5ea7b7c1511baea81e5ea2b789afac7e55eb773c1d'

def rebuild(root):
    stock=root/'public/stock_watch'
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    model=prepare(root/'research_data/staged/portal_game_logs',v)
    prev=None
    for i in range(4):
        d=root/str(i)
        day,base=predict(d,v,*model)
        x=panel(d,model[1],methods,base)
        carry(x,prev)
        calibrate(x,prev)
        x['candidate']=adjust(x,prev)
        if i==1:development=x
        prev=x
    data=x[['team']+PRICES].sort_index().to_csv(lineterminator='\n').encode()
    check(day=='2026-12-19' and hashlib.sha256(data).hexdigest()==FINGERPRINT,'Frozen forecasts differ')
    print('Frozen forecasts matched',len(x))
    return x,development

def verified(folder,start,end):
    cover=load(folder/'coverage.json')
    manifest=load(folder/'manifest.json')
    check(cover['season']==manifest['season']==2027,'Wrong season')
    # A holiday can have no games. Require a subsequent scan, not a game on the last day.
    if cover['latestScannedDate']<=end or cover['checkedAt'][:10]<=end:
        raise SystemExit('PENDING: need a verified scan after '+end)
    check(cover['status']=='COMPLETE' and not any(cover.get(k) for k in
          ['missingGameIds','scoreMismatchGameIds','duplicateSourceGameIds','sourceErrors',
           'sourceDisappearedDates','unresolvedByDate']),'Incomplete coverage')
    check(cover['verifiedCompletedGames']==cover['publishedTotalGames']==manifest['gamesVerified'],
          'Coverage and log totals disagree')
    expected={}
    for date,group in cover['completedByDate'].items():
        if start<date<=end:
            for game,score in group.items():
                check(game not in expected,'Duplicate schedule game')
                expected[game]=sorted(score)
    actual={}
    seen=set()
    for i in range(128):
        doc=load(folder/f'games_{i:03}.json')
        check(doc['shard']==i and doc['season']==2027,'Wrong shard')
        for pid,rows in doc['players'].items():
            for row in rows:
                if start<row[2]<=end:
                    key=row[1]
                    check((pid,key) not in seen,'Duplicate player game')
                    seen.add((pid,key))
                    score=sorted(row[6:8])
                    check(actual.setdefault(key,score)==score,'Conflicting final score')
    check(bool(expected) and expected==actual,'Scheduled games and verified boxes differ')
    print('Verified games',len(actual),start,'exclusive through',end)

def score(frame,folder,start,end):
    verified(folder,start,end)
    rs,ts=games(folder,start,end)
    b=frame[frame.team.isin(ts)].copy()
    check(len(b)>1,'Insufficient outcomes')
    targets=pd.DataFrame([box(rs[i,t],len(ts[t])) for i,t in b.team.items()],index=b.index)
    print('Observed players, schools, zero-appearance players',len(b),b.team.nunique(),
          sum(not rs[i,t] for i,t in b.team.items()))
    print('Order: live, V5.4, V5.5. Paired team intervals vs live and V5.5 vs V5.4')
    for k in ['production','mpg']:
        for label,g in [('all',b),('changed',b[b.candidate!=b.stock]),*b[b.eligible].groupby('group')]:
            if len(g)<20 or g.team.nunique()<2:continue
            y=zscore(rankdata(targets.loc[g.index,k]))
            s=[y*zscore(rankdata(g[c])) for c in PRICES]
            check(np.isfinite(s).all(),'Undefined ranks')
            print(k,label,len(g),np.round([r.mean() for r in s],5),
                  gain(g,s[1],s[0]),gain(g,s[2],s[0]),gain(g,s[2],s[1]))

if __name__=='__main__':
    folder=Path(sys.argv[1])
    if len(sys.argv)==2:verified(folder,'2026-12-19','2026-12-24')
    else:
        final,dev=rebuild(Path(sys.argv[2]))
        if sys.argv[3]=='--rehearse':
            print('DEVELOPMENT REPLAY ONLY')
            score(dev,folder,'2026-12-13','2026-12-18')
        else:score(final,folder,'2026-12-19','2026-12-24')
