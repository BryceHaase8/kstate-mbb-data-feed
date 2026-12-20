"""Local V6.0 release rehearsal. Supply the publisher scripts on PYTHONPATH."""
from nil_daily_shadow import (load,save,check,validate,record,digest,MODEL,MANIFEST,
                              shutil,tempfile,Path,sys)
from nil_v60 import panels,update
from nil_v58 import games
from publish_guard import check as guard

BASE='nil-v4-relative-v3-adaptive-guard-d1-verified-v1-2026-12-06'
RELEASE=BASE+'-calibrated-v60'
ALLOWED={'FRESHMAN_HS','LEGACY_MODEL_PRESEASON_PRESERVED','V4_OR_ARCHIVED_ESPN'}
STATE='private_state.json'

def seed(previous,logs):
    prior=load(previous/MODEL)
    if prior['release']==RELEASE:
        data=load(previous/STATE)
        check(data['feed']==digest(previous/MODEL),'State mismatch')
        check(all(prior['byESPNId'][i]['value']==v for i,(_,v) in data['rows'].items()
                  if i in prior['byESPNId']),'State price mismatch')
        return {i:(frozenset(ids),v) for i,(ids,v) in data['rows'].items()}
    check(prior['release']==BASE+'-calibrated-v55','Unexpected previous model')
    info=load(logs/'manifest.json')
    check(info['generatedAt'][:10]==prior['generatedAt'][:10],'Previous logs mismatch')
    rows,_=games(logs,'2026-10-01',info['latestGameDate'])
    state={}
    for (i,t),rs in rows.items():
        if i in prior['byESPNId']:
            ids=state.get(i,(set(),))[0]
            state[i]=(ids.union(r[1] for r in rs),prior['byESPNId'][i]['value'])
    return state

def build(d,x,previous,logs,out):
    check(__debug__ and not out.exists(),'Require assertions and fresh output')
    model=load(d/'nil.json')
    day=model['generatedAt'][:10]
    old=load(previous/MODEL)
    hist=previous/'stock_watch'
    manifest=load(hist/MANIFEST)
    audit=load(d/'audit.json' if (d/'audit.json').exists() else d/'public'/(MODEL+'.manifest.json'))
    info=load(d/'public/portal_game_logs_2027/manifest.json')
    check(info['season']==2027 and info['shards']==128 and info['latestGameDate']<=day and
          info['generatedAt'][:10]==day==model['factualGeneratedAt'][:10]==audit['asOf'],'Stale snapshot')
    check(day>manifest['latestDate']==old['generatedAt'][:10],'Already published')
    check(model['release']==audit['release']==BASE,'Wrong upstream')
    check(digest(d/'public/portal_factual_data.json')==audit['sha256']['factual'],'Factual hash mismatch')
    rows=model['byESPNId']
    check(len(rows)==audit['count'] and len(x)>=.95*info['playersWithGames'] and
          set(x.index[x.active])=={i for i,r in rows.items() if r['status']=='UPDATED'},'Coverage')
    state,a=update(x,seed(previous,logs))
    for i,val in a.value.items():
        r=rows[i]
        check(r['value']==x.at[i,'stock'],'Source mismatch')
        if val!=r['value']:
            check(r['status']=='UPDATED' and r['anchorType'] in ALLOWED and
                  x.at[i,'source']!='protected','Protected price')
            r.update(value=int(val),calibration='V6.0' if a.at[i,'reason']!='held'
                     else old['byESPNId'][i].get('calibration','CARRIED'))
    model['release']=audit['release']=RELEASE
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp)/'bundle'
        watch=root/'stock_watch'
        shutil.copytree(hist,watch)
        save(root/MODEL,model)
        check((root/MODEL).stat().st_size<5000000,'Proxy limit')
        audit['sha256'].update(upstreamFeed=digest(d/'nil.json'),candidateFeed=digest(root/MODEL))
        meta=root/(MODEL+'.manifest.json')
        save(meta,audit)
        validate(root/MODEL,meta,previous/MODEL)
        guard(root/MODEL,previous/MODEL,d/'public/portal_factual_data.json')
        check(record(root/MODEL,watch,previous_model_file=previous/MODEL)['appended'],'No snapshot')
        after=load(watch/MANIFEST)
        check(after['dates']==manifest['dates']+[day] and after['latestDate']==day,'History drift')
        check(sum(t['toRelease']==RELEASE for t in after['modelTransitions'])==1,'Transition')
        month=day[:7]+'.json'
        shard=load(watch/month)
        if (hist/month).exists():
            check(all(shard['byESPNId'][i][:-1]==v for i,v in load(hist/month)['byESPNId'].items()),'History changed')
        check(all(shard['byESPNId'][i][-1]==r['value'] for i,r in rows.items()),'Price mismatch')
        save(root/STATE,dict(feed=digest(root/MODEL),rows={i:[sorted(ids),v] for i,(ids,v) in state.items()}))
        check(seed(root,None)==state,'State round trip')
        root.rename(out)
    print(day,a.reason.value_counts().to_dict(),(a.value!=x.stock).sum())

if __name__=='__main__':
    past,stock,d,previous,logs,out=map(Path,sys.argv[1:])
    build(d,next(panels(past,stock,[d]))[1],previous,logs,out)
