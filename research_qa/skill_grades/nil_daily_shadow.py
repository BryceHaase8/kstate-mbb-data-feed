"""Local-only release rehearsal. Never writes to public or replaces prior bundles."""
import json, shutil, tempfile
from datetime import date
from hashlib import sha256
from nil_stage import Path, sys, pd, prepare, panel, predict, adjust, load, check
from record_stock_history import record
from validate_publish import check as validate

MODEL='nil_estimation_model_2027.json'
MANIFEST='manifest_2027.json'
STATE='shadow_state.json'
SUFFIX='-calibrated-v55'

def save(path,obj):
    path.write_text(json.dumps(obj,allow_nan=False,separators=(',',':')))

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def restore(previous):
    state=load(previous/STATE)
    prior=load(previous/MODEL)
    check(state['feed']==digest(previous/MODEL),'State/feed mismatch')
    p=pd.DataFrame.from_dict(state['rows'],orient='index')
    p['events']=p.events.map(frozenset)
    check(all(prior['byESPNId'][i]['value']==v for i,v in p.candidate.items()),'State drift')
    return p

def build(d,x,previous,output):
    check(__debug__,'Python assertions required')
    check(not output.exists(),'Destination already exists')
    model=load(d/'nil.json')
    audit=load(d/'audit.json')
    day=model['generatedAt'][:10]
    history=previous/'stock_watch'
    manifest=load(history/MANIFEST)
    prev=load(previous/MODEL)
    logs=load(d/'public/portal_game_logs_2027/manifest.json')
    check(logs['season']==2027 and logs['shards']==128 and
          logs['latestGameDate']<=day and logs['generatedAt'][:10]==day and
          model['factualGeneratedAt'][:10]==day,'Mismatched log or source date')
    check(day>manifest['latestDate']==prev['generatedAt'][:10],'Stale or repeated date')
    check(date.fromisoformat(day).year in (2026,2027),'Unexpected season')
    check(model['release']==audit['release'] and audit['asOf']==day and
          SUFFIX not in model['release'],'Wrong upstream release')
    live=model['byESPNId']
    check(len(x)>=.95*logs['playersWithGames'],'Incomplete panel')
    check(x.index.is_unique and set(x.index)<=set(live) and
          len(x)>=1000 and len(live)==audit['count'],'Coverage')
    launched=prev['release'].endswith(SUFFIX)
    check(prev['release']==model['release']+(SUFFIX if launched else ''),'Unexpected policy change')
    prior=restore(previous) if launched else None
    if launched:
        check(len(x)>=.95*len(prior),'Panel coverage loss')
    values=adjust(x,prior)
    for i,price in values.items():
        r=live[i]
        check(r['value']==x.at[i,'stock'] and (r['status']=='UPDATED')==x.at[i,'active'],'Wrong source')
        if price!=r['value']:
            check(r['status']=='UPDATED' and r['anchorType'] in
                  {'FRESHMAN_HS','V4_OR_ARCHIVED_ESPN','LEGACY_MODEL_PRESEASON_PRESERVED'},'Protected price')
            r.update(value=int(price),calibration='V5.5')
    model['release']+=SUFFIX
    audit['release']=model['release']
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root=Path(tmp)/'bundle'
        watch=root/'stock_watch'
        shutil.copytree(history,watch)
        save(root/MODEL,model)
        check((root/MODEL).stat().st_size<5000000,'Proxy limit')
        audit['sha256'].update(upstreamFeed=digest(d/'nil.json'),candidateFeed=digest(root/MODEL))
        save(root/(MODEL+'.manifest.json'),audit)
        validate(root/MODEL,root/(MODEL+'.manifest.json'),previous/MODEL)
        check(record(root/MODEL,watch,previous_model_file=previous/MODEL)['appended'],'No snapshot')
        after=load(watch/MANIFEST)
        check(after['dates']==manifest['dates']+[day] and after['latestDate']==day,'Date drift')
        events=[e for e in after['modelTransitions'] if e['toRelease']==model['release']]
        check(len(events)==1 and (launched or events[0]['date']==day),'Transition drift')
        month=day[:7]+'.json'
        old=load(history/month) if (history/month).exists() else {'dates':[],'byESPNId':{}}
        shard=load(watch/month)
        check(shard['dates']==old['dates']+[day],'Month drift')
        check(all(shard['byESPNId'][i][:-1]==v for i,v in old['byESPNId'].items()),'History changed')
        check(all(shard['byESPNId'][i][-1]==r['value'] for i,r in live.items()),'Price mismatch')
        state=x[['team','group','active','stock']].copy()
        state['candidate']=values
        state['events']=x.events.map(sorted)
        save(root/STATE,dict(feed=digest(root/MODEL),rows=state.to_dict('index')))
        restore(root)
        root.rename(output)
    print(day,'adjustments',sum(values!=x.stock),'net',sum(values-x.stock))

def run(out,previous,past,stock,*dirs):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    model=prepare(past,v)
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    for d in dirs:
        day,b=predict(d,v,*model)
        x=panel(d,model[1],methods,b)
        build(d,x,previous,out/day)
        previous=out/day

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
