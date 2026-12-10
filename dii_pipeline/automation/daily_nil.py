#!/usr/bin/env python3
"""DII research V8 update: recompute exact frozen V6 rotation probabilities.
Keep frozen per-role V3 price anchors, original discount and $500k maximum.
Not a new native NIL score; no retraining, DI model access or staff data access.
"""
from pathlib import Path
import argparse,csv,json,math,re,unicodedata,datetime,statistics,hashlib,base64,gzip

def price(value):
    if not math.isfinite(value) or value<0:raise ValueError('invalid price proxy')
    return min(500000,max(10000,1000*math.floor((10000+490000*(value/1500000)**2.2)/1000+.5)))
def norm(v):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',str(v or '')).encode('ascii','ignore').decode().lower())
def broad(p):
    s=str(p).lower().split(' lbs')[0];s=re.sub(r"\d+['’]\d+.*$",'',s).strip();g=bool(re.search(r'\b(?:g|guard)\b',s));f=bool(re.search(r'\b(?:f|forward)\b',s));c=bool(re.search(r'\b(?:c|center)\b',s));return 'hybrid' if sum([g,f,c])>1 else 'guard' if g else 'forward' if f else 'center' if c else 'unknown'
def numeric(x):
    try:
        v=float(x);return v if math.isfinite(v) else None
    except (TypeError,ValueError):return None

def probabilities(model,features):
    z=[]
    for m in model['models']:
        v=m['intercept']+sum(c*((x if x is not None else med)-avg)/sd for x,med,avg,sd,c in zip(features,m['median'],m['mean'],m['scale'],m['coef']))
        q=1/(1+math.exp(-max(-700,min(700,v))));z.append(min(q,z[-1]) if z else q)
    return [1-z[0],z[0]-z[1],z[1]-z[2],z[2]]
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def context(rows):
    sides={}
    for r in rows:
        key=(r['team_id'],r['side']);
        if key in sides:raise ValueError('duplicate team total')
        sides[key]=r
    t={}
    for (id,side),r in sides.items():
        if side!='team':continue
        g=numeric(r.get('gp'));p=numeric(r.get('pts'));o=numeric(sides.get((id,'opponents'),{}).get('pts'));og=numeric(sides.get((id,'opponents'),{}).get('gp'))
        if g and g>0 and p is not None and o is not None and (og is None or og==g):t[id]={'gp':g,'margin':(p-o)/g}
    # pandas rank(pct=True) tie average, same training and V6 inference definition.
    ordered=sorted(t,key=lambda id:t[id]['margin']);i=0
    while i<len(ordered):
        j=i+1
        while j<len(ordered) and t[ordered[j]]['margin']==t[ordered[i]]['margin']:j+=1
        for id in ordered[i:j]:t[id]['pct']=(i+1+j)/2/len(ordered)
        i=j
    return t

def features(row,a,t):
    if row['stats_status']!='reported' or norm(row['name'])!=norm(a['name']) or norm(row['team'])!=norm(a['school']):return None
    k=['minutes','gp','pts','reb','ast','fgm','fg3m','fga'];v=[numeric(row.get(c)) for c in k]
    if any(x is None or x<0 for x in v):return None
    mi,g,p,r,ast,fgm,fg3m,fga=v
    if mi<a['baselineMinutes']-.01 or g<a['baselineGP'] or g<=0 or mi/g>42 or g>t['gp'] or fgm>fga or fg3m>fgm:return None
    mi,g,p,r,ast,fgm,fg3m,fga=[x+y for x,y in zip(v,a['prior'])];h=numeric(row.get('height_in'));pos=a['source_role'];relative={'guard':75,'forward':79,'center':82,'hybrid':79}.get(pos)
    teamgp=t['gp']+a['priorTeamGames'];
    if mi<=0 or g<=0 or teamgp<g-1e-7:return None
    return [mi/g,h,(40*p+120*15)/(mi+120),(40*r+120*6)/(mi+120),(40*ast+120*2.5)/(mi+120),(fgm+.5*fg3m+30*.51)/(fga+30),math.log(53),1.,mi/teamgp,*[float(pos==p) for p in ['guard','forward','center','hybrid']],h-relative if h is not None and relative is not None else None,t['pct']-.5,1.]

def score(source,model,anchors):
    t=context(read(source/'d2_team_totals.csv'));rows=read(source/'d2_player_season_stats.csv');by={r['player_key']:r for r in rows};
    if len(rows)!=len(by) or len(t)<265 or len(anchors)!=3889 or len(rows)<4500:raise ValueError('source/anchor coverage')
    out={};held={}
    for a in anchors:
        key=a['id'][4:];r=by.get(key)
        if r is None or r.get('season')!='2026-27' or r.get('team_id') not in t:held[a['id']]='missing_context';continue
        x=features(r,a,t[r['team_id']]);
        if x is None:held[a['id']]='invalid_or_regressed';continue
        q=probabilities(model,x);v=sum(w*p for w,p in zip(q,a['prices']));
        out[a['id']]={'estimatedNil':price(v),'fetchedAt':r['fetched_at'],'probabilities':q}
    return out,held

SEED_SHA='4964fb9eb01b0a716074e346a9fd894cab8a6eee297098a9ac6248036c37d25c'
POLICY='dii-v8-frozen-role-reweight-v1'
def load_seed(path):
    raw=gzip.decompress(base64.b64decode(path.read_text().strip(),validate=True))
    if hashlib.sha256(raw).hexdigest()!=SEED_SHA:raise ValueError('private seed checksum mismatch')
    d=json.loads(raw);a=d['anchors'];m=d['model']
    if len(a)!=3889 or len({x['id'] for x in a})!=3889 or len(m['models'])!=3:raise ValueError('private seed structure')
    return m,a

def stamp(v):
    try:return datetime.datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
    except (ValueError,TypeError,AttributeError):return -1

def valid_nil(v):return type(v) is int and 10000<=v<=500000 and v%1000==0

def good_stats(r):
    if r.get('status')!='reported':return False
    gp=numeric(r.get('gp'));mpg=numeric(r.get('mpg'));gs=numeric(r.get('gs'))
    if gp is None or gp<=0 or gp%1 or mpg is None or not 0<=mpg<=45 or (gs is not None and (gs%1 or not 0<=gs<=gp)):return False
    vals=[numeric(r.get(k)) for k in ('ppg','rpg','apg','twoPM','twoPA','threePM','threePA','ftm','fta')]
    if any(v is None or v<0 for v in vals):return False
    p,reb,ast,m2,a2,m3,a3,fm,fa=vals
    return m2<=a2 and m3<=a3 and fm<=fa and abs(p*gp-(2*m2+3*m3+fm))<.05

def identity(r):return (r['id'].split(':')[1],norm(r.get('name')),norm(r.get('school')))

def reconcile(d,previous):
    if not previous:return set(),0
    if previous.get('season')!=d['season'] or previous.get('division')!='DII' or stamp(previous.get('sourceFetchedThrough'))>stamp(d.get('sourceFetchedThrough')) or previous.get('masseyAsOf','')>d['masseyAsOf']:raise ValueError('prior feed newer or wrong season')
    old={p['id']:p for p in previous['players']};new={p['id']:p for p in d['players']}
    if len(new)!=len(d['players']) or len(old)!=len(previous['players']):raise ValueError('duplicate identity')
    old_names={identity(p):p['id'] for p in old.values()};keep=set();conflicts=0
    for id,p in list(new.items()):
        o=old.get(id)
        if o and identity(p)!=identity(o):new[id]=dict(o);keep.add(id);conflicts+=1;continue
        if not o and identity(p) in old_names and old_names[identity(p)]!=id:del new[id];conflicts+=1;continue
        if o and (stamp(p.get('fetchedAt'))<stamp(o.get('fetchedAt')) or (good_stats(o) and (not good_stats(p) or p['gp']<o['gp'] or p['gp']*p['mpg']+.1<o['gp']*o['mpg']))):new[id]=dict(o);keep.add(id)
    for id,p in old.items():
        if id not in new:new[id]=dict(p);keep.add(id)
    d['players']=list(new.values());return keep,conflicts

def enrich(source,model,anchors,feed,previous=None,source_commit=None):
    d=json.loads(feed.read_text())
    if d.get('schemaVersion')!=1 or d.get('division')!='DII' or d.get('season')!='2026-27':raise ValueError('factual feed contract')
    prev=json.loads(previous.read_text()) if previous and previous.exists() else {}
    keep,conflicts=reconcile(d,prev)
    out,held=score(source,model,anchors);rows={p['id']:p for p in d['players']};old={p['id']:p for p in prev.get('players',[])};good=0;retained=0
    date=d['sourceFetchedThrough']
    for id,r in rows.items():
        # The factual build is not a pricing authority. Only this step assigns prices.
        for k in ('estimatedNil','nilAsOf','valuationState'):r.pop(k,None)
        result=out.get(id)
        if id not in keep and result and good_stats(r) and r['fetchedAt']==result['fetchedAt']:
            r.update(estimatedNil=result['estimatedNil'],nilAsOf=date,valuationState='updated');good+=1;continue
        o=old.get(id)
        prior_date=(o.get('nilAsOf') or prev.get('valuationSourceFetchedThrough')) if o else None
        if o and identity(o)==identity(r) and good_stats(r) and valid_nil(o.get('estimatedNil')) and 0<stamp(prior_date)<=stamp(date) and prev.get('valuationPolicy')==POLICY:
            r.update(estimatedNil=o['estimatedNil'],nilAsOf=prior_date,valuationState='retained');retained+=1
    if good<3800 or good+retained>len(anchors):raise ValueError('scored feed coverage')
    teams={t['id'] for t in d['teams']};ranks=[t['rank'] for t in d['teams'] if t.get('rank') is not None]
    if len(teams)<275 or len(teams)!=len(d['teams']) or len(ranks)<275 or len(set(ranks))!=len(ranks) or len(rows)<4500 or len(rows)>6000 or sum(good_stats(p) for p in rows.values())<3800 or any(':'.join(p['id'].split(':')[:2]) not in teams or stamp(p.get('fetchedAt'))<0 or stamp(p.get('fetchedAt'))>stamp(date) for p in rows.values()):raise ValueError('final factual feed coverage')
    d.update(valuationPolicy=POLICY,valuationSourceFetchedThrough=date,valuationCount=good+retained,valuationFreshCount=good,valuationHeldCount=retained,valuationSeedSHA256=SEED_SHA,sourceCommit=source_commit,refreshAudit={'retainedRecords':len(keep),'identityConflicts':conflicts,'heldAnchors':len(held)})
    tmp=feed.with_suffix('.tmp');tmp.write_text(json.dumps(d,separators=(',',':'),allow_nan=False));tmp.replace(feed)
    vals=[r['estimatedNil'] for r in rows.values() if 'estimatedNil' in r]
    print(json.dumps({'scored':good,'retained_prices':retained,'held_anchors':len(held),'retained_records':len(keep),'identity_conflicts':conflicts,'median':statistics.median(vals),'max':max(vals),'10k_50k':sum(v<=50000 for v in vals),'250k_plus':sum(v>=250000 for v in vals),'sourceCommit':source_commit,'masseyAsOf':d['masseyAsOf'],'masseyStatus':d['masseyStatus'],'logos':sum(bool(t.get('logo')) for t in d['teams']),'players':len(rows)}))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--seed',type=Path,required=True);ap.add_argument('--feed',type=Path,required=True);ap.add_argument('--previous-feed',type=Path);ap.add_argument('--source-commit');a=ap.parse_args();model,anchors=load_seed(a.seed);enrich(a.source,model,anchors,a.feed,a.previous_feed,a.source_commit)
