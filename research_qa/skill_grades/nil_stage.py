"""Private staging only. Rebuild from ordered V5 snapshots. Never update the source."""
import json
from nil_v53 import Path,sys,load,prepare,predict,panel,carry,np,pd,games,box,gain,rankdata,zscore
from nil_v54 import calibrate

def check(ok,msg):
    if not ok:raise ValueError(msg)

def adjust(x,prev):
    protected=~x.active | (x.group=='provisional')
    result=x['select'].where(~protected,x.stock).copy()
    locked=[]
    if prev is not None:
        locked=[i for i in x.index.intersection(prev.index) if not protected[i]
                and prev.at[i,'active'] and x.at[i,'events']==prev.at[i,'events']
                and x.at[i,'team']==prev.at[i,'team'] and x.at[i,'stock']==prev.at[i,'stock']
                and x.at[i,'group']==prev.at[i,'group']]
        result.loc[locked]=prev.loc[locked,'candidate']
    delta=result-x.stock
    excess=int(delta.sum())
    if excess:
        direction=1 if excess>0 else -1
        room=(delta*direction).drop(index=locked).clip(lower=0)
        room=room[room>0].sort_index()
        total=int(room.sum())
        check(total>=abs(excess),'Defer snapshot: insufficient unlocked dollars')
        # Exact integer apportionment. Reduce only the larger side of the pool.
        parts=[divmod(int(v)*abs(excess),total) for v in room]
        trim=pd.Series([q for q,r in parts],index=room.index,dtype='int64')
        order=sorted(range(len(parts)),key=lambda j:-parts[j][1])
        trim.iloc[order[:abs(excess)-int(trim.sum())]]+=1
        result.loc[room.index]-=direction*trim
    check(result.sum()==x.stock.sum() and result.between(5000,20000000).all(),'Invalid pool')
    check(result[protected].equals(x.stock[protected]),'Protected valuation changed')
    check(result.between(np.minimum(x.stock,x['select']),np.maximum(x.stock,x['select'])).drop(index=locked).all(),'Direction')
    return result

def stage(d,x,output):
    model=load(d/'nil.json')
    root=d/'public/stock_watch'
    manifest=load(root/'manifest_2027.json')
    day=manifest['latestDate']
    month=day[:7]+'.json'
    hist=load(root/month)
    rows=model['byESPNId']
    check(model['season']==hist['season']==manifest['season']==2027 and
          day==model['generatedAt'][:10]==hist['dates'][-1]==manifest['dates'][-1],'Date mismatch')
    check(set(rows)==set(hist['byESPNId']) and model['playerCount']==len(rows)
          and x.index.is_unique and set(x.index)<=set(rows),'Coverage mismatch')
    release=model['release']
    check('v4-relative-v3' in release and 'calibrated-v55' not in release,'Wrong upstream')
    model['release']=release+'-calibrated-v55'
    check(all(t['date']<day for t in manifest['modelTransitions']),'Transition conflict')
    manifest['modelTransitions'].append(dict(date=day,fromRelease=release,toRelease=model['release'],
          reason='IN_SEASON_NIL_MODEL_RECALIBRATION',shortPeriodComparisonPolicy='NOT_COMPARABLE_ACROSS_VERSION'))
    for i,r in rows.items():
        series=hist['byESPNId'][i]
        check(len(series)==len(hist['dates']) and series[-1]==r['value'],'History mismatch')
        if i in x.index:
            check(x.at[i,'stock']==r['value'],'Source mismatch')
            val=int(x.at[i,'candidate'])
            if val!=r['value']:
                check(r['status']=='UPDATED' and r['anchorType'] in
                      {'FRESHMAN_HS','V4_OR_ARCHIVED_ESPN','LEGACY_MODEL_PRESEASON_PRESERVED'},'Protected row')
                r['value']=series[-1]=val
                r['calibration']='V5.5'
    files={'nil_estimation_model_2027.json':model,'stock_watch/'+month:hist,
           'stock_watch/manifest_2027.json':manifest}
    encoded={k:json.dumps(v,separators=(',',':'),allow_nan=False).encode() for k,v in files.items()}
    check(len(encoded['nil_estimation_model_2027.json'])<5000000,'Proxy limit')
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    (output/'stock_watch').mkdir()
    for k,v in encoded.items():(output/k).write_bytes(v)
    print('shadow bytes',list(map(len,encoded.values())))

def audit(x,prev):
    x['candidate']=adjust(x,prev)
    print('changed',sum(x.candidate!=x.stock),'reversals before',sum((x.neutral-x.stock)*(x.hold-x.stock)<0))
    check(adjust(x,x).equals(x.candidate),'Non-idempotent snapshot')

def run(output,past,stock,outcomes,*dirs):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    model=prepare(past,v)
    prev=None
    for d in dirs:
        day,base=predict(d,v,*model)
        x=panel(d,model[1],methods,base)
        carry(x,prev)
        calibrate(x,prev)
        audit(x,prev)
        end=(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat()
        if load(outcomes/'manifest.json')['latestGameDate']>=end:
            rs,ts=games(outcomes,day,end)
            b=x[x.team.isin(ts)]
            y=zscore(rankdata([box(rs[i,t],len(ts[t]))['production'] for i,t in b.team.items()]))
            scores=[y*zscore(rankdata(b[k])) for k in ['stock','neutral','candidate']]
            print(day,len(b),np.round([s.mean() for s in scores],5),gain(b,scores[2],scores[0]))
        else:print('pending',end)
        prev=x
    stage(d,x,output)

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
