#!/usr/bin/env python3
"""Append-only calendar-day NIL stock prices to monthly public GitHub repository shards.

One price per ESPN ID and calendar day, overwritten only by a newer VALIDATED
score on the same day. Dated history never gets revised on later days.
The preseason anchor is immutable and separate from daily movements.
"""
import argparse,json,pathlib,datetime,math

MIN_PRICE,MAX_PRICE=20000,20000000

def is_price(n):
 return type(n) is int and MIN_PRICE<=n<=MAX_PRICE

def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False)+'\n',encoding='utf-8')

def load(path):return json.loads(path.read_text(encoding='utf-8'))

def record(candidate,root,asof=None,previous_model_file=None):
 payload=load(pathlib.Path(candidate));root=pathlib.Path(root)
 if payload.get('schemaVersion')!=1 or payload.get('model')!='NIL Estimation Model' or payload.get('season')!=2027 or payload.get('policyVersion')!=3:raise ValueError('Wrong pricing model/schema')
 entries=payload.get('byESPNId',{})
 if len(entries)<1000 or len(entries)!=payload.get('playerCount'):raise ValueError('Invalid scoring coverage')
 baseline_path=root/'preseason_2027.json';anchor=load(baseline_path)
 if anchor.get('schemaVersion')!=1 or anchor.get('season')!=2027 or len(anchor.get('byESPNId',{}))<1000:raise ValueError('Missing immutable preseason anchor')
 anchored=anchor['byESPNId']
 # An exact-ID staff-reviewed opening correction changes the EFFECTIVE prior
 # without rewriting the immutable original 2026-10-27 price reference.
 reviewed={}
 review_path=root/'opening_price_corrections_2027.json'
 if review_path.exists():
  review_doc=load(review_path)
  if (review_doc.get('schemaVersion')!=1 or review_doc.get('season')!=2027 or
      review_doc.get('policy')!='STAFF_APPROVED_OPENING_PRICE_CORRECTIONS_V1'):
   raise ValueError('Invalid reviewed opening NIL correction register')
  day=str(payload.get('generatedAt',''))[:10]
  for pid,review in (review_doc.get('byESPNId') or {}).items():
   original=review.get('sourceBaseline');value=review.get('value');effective=review.get('effectiveDate')
   if (not str(pid).isdigit() or pid not in anchored or
       type(original) is not int or anchored[pid]!=original or
       not is_price(value) or not isinstance(effective,str) or
       review.get('reviewType')!='INTERNATIONAL_PRO_PRESEASON_STAFF_REVIEWED'):
    raise ValueError('Unverified opening NIL review '+str(pid))
   if effective<=day:
    reviewed[pid]=value
 # Five November 5 roster IDs may get a dated V4 opening rebase. Two
 # were part of the older immutable roster cohort, so validate and carry
 # their effective prior separately without rewriting the October snapshot.
 rebases={}
 late_pre=root/'late_entrant_baselines_2027.json'
 if late_pre.exists():
  late_doc=load(late_pre)
  if (late_doc.get('schemaVersion')!=1 or late_doc.get('season')!=2027 or
      late_doc.get('policy')!='LATE_ADDITION_STAFF_APPROVED_OPENING_BASELINE_V1'):
   raise ValueError('Invalid late roster register')
  day=str(payload.get('generatedAt',''))[:10]
  for id,entry in (late_doc.get('byESPNId') or {}).items():
   if id not in anchored:continue
   existing=anchored[id]
   permitted=(id in ('5180837','5313437') and
     entry.get('baselineMigrationReason')=='STAFF_DIRECTED_NOV05_V4_ROSTER_REIDENTIFICATION' and
     str(entry.get('approvedBy') or '').startswith('Staff direction in 2026-11-05 project chat:') and
     type(entry.get('sourcePreviouslyPublishedPreseason')) is int and
     existing==entry['sourcePreviouslyPublishedPreseason'] and
     ((id=='5180837' and entry.get('sourcePreviouslyPublishedAnchorType')=='LEGACY_MODEL_PRESEASON_PRESERVED'
       and entry.get('source')=='USER_SUPPLIED_V4_ORIGINAL_SCORER_TORVIK_2025_26')
      or (id=='5313437' and entry.get('sourcePreviouslyPublishedAnchorType')=='SITE_UNMODELED_PROVISIONAL_50000'
       and entry.get('source')=='V4_TEAM_COHORT_PROXY_NO_VERIFIED_2025_26_STATS')))
   if not permitted:raise ValueError('Invalid older-cohort roster opening rebase '+id)
   if entry.get('effectiveDate','')<=day:rebases[id]=entry['value']
 if len(set(anchored)&set(entries))<min(1000,int(len(anchored)*.8)):raise ValueError('Severe identity coverage loss')
 for id,v in entries.items():
  if not str(id).isdigit() or not is_price(v.get('value')):raise ValueError('Invalid ID/price')
  if id in anchored and v.get('preseason')!=reviewed.get(id,rebases.get(id,anchored[id])):
   raise ValueError('Immutable effective preseason prior changed for '+id)
  if id in reviewed and v.get('anchorType')!='INTERNATIONAL_PRO_PRESEASON_STAFF_REVIEWED':
   raise ValueError('Reviewed opening NIL identity misclassified '+id)
 for pid in reviewed:
  if pid not in entries:raise ValueError('Reviewed opening NIL identity absent from model '+pid)
 # Late entrants have their own irreversible dated opening reference.
 # Do not rewrite the October 27 cohort or backfill days before inclusion.
 late_path=root/'late_entrant_baselines_2027.json'
 if late_path.exists():
  late=load(late_path)
  if late.get('schemaVersion')!=1 or late.get('season')!=2027 or late.get('policy')!='LATE_ADDITION_STAFF_APPROVED_OPENING_BASELINE_V1':
   raise ValueError('Invalid late NIL baseline register')
  day=str(payload.get('generatedAt',''))[:10]
  for pid,base in (late.get('byESPNId') or {}).items():
   amount=base.get('value');effective=base.get('effectiveDate')
   if not str(pid).isdigit() or not is_price(amount) or not isinstance(effective,str):
    raise ValueError('Invalid or duplicate later-opening ESPN identity '+str(pid))
   if effective<=day and (pid not in entries or entries[pid].get('preseason')!=amount or entries[pid].get('anchorType')!='LATE_ENTRANT_BASELINE_2027'):
    raise ValueError('Late-entrant prior absent or altered '+str(pid))
 manifest_path=root/'manifest_2027.json';manifest=load(manifest_path)
 if manifest.get('schemaVersion')!=1 or manifest.get('season')!=2027:raise ValueError('Invalid history manifest')
 day=asof or str(payload.get('generatedAt',''))[:10]
 try:today=datetime.date.fromisoformat(day)
 except (ValueError,TypeError):raise ValueError('Invalid snapshot date')
 if day!=str(payload.get('generatedAt',''))[:10]:raise ValueError('Snapshot date differs from scored as-of')
 # Model-policy upgrades are NOT basketball performance. Date them explicitly
 # so day/week/month Stock Watch does not compare incompatible methods.
 if 'historyPendingFrom' in payload and not previous_model_file:
  raise ValueError('Current-only quote needs the previous release')
 if previous_model_file:
  previous=load(pathlib.Path(previous_model_file))
  old_release=previous.get('release');new_release=payload.get('release')
  if (previous.get('season')!=2027 or previous.get('model')!='NIL Estimation Model'
      or str(previous.get('generatedAt') or '')[:10]>day):
   raise ValueError('Invalid previous NIL model for transition')
  # Dec 21 only. Keep the V5.5 history matrix immutable while the current
  # player endpoint quotes V6. The next dated comparison starts from V5.5.
  if 'historyPendingFrom' in payload or 'historyPendingFrom' in previous:
   base='nil-v4-relative-v3-adaptive-guard-d1-verified-v1-2026-12-06-calibrated-'
   v55,v60=base+'v55',base+'v60'
   frozen='2026-12-21'
   event=manifest['modelTransitions'][-1]
   if not (manifest['latestDate']==manifest['dates'][-1]==event['date']==frozen
           and event['toRelease']==v55 and previous['generatedAt'][:10]==frozen):
    raise ValueError('Unexpected frozen history')
   if 'historyPendingFrom' in previous:
    if old_release!=v60 or previous['historyPendingFrom']!=v55:
     raise ValueError('Invalid pending transition')
    old_release=v55
   if 'historyPendingFrom' in payload:
    if not (day==frozen and new_release==v60 and old_release==payload['historyPendingFrom']==v55):
     raise ValueError('Invalid current-only quote')
    matrix=load(root/'2026-12.json')
    if (matrix['dates'][-1]!=frozen or set(matrix['byESPNId'])!=set(entries)
        or any(len(v)!=len(matrix['dates']) or not is_price(v[-1])
               for v in matrix['byESPNId'].values())):
     raise ValueError('Invalid frozen price matrix')
    if 'historyPendingFrom' not in previous and any(
        previous['byESPNId'][i]['value']!=v[-1] for i,v in matrix['byESPNId'].items()):
     raise ValueError('Previous price differs from frozen matrix')
    print('Current V6.0 quotes validated. Retained December 21 V5.5 history.')
    return {'appended':False,'updated':0}
   if day<=frozen:
    raise ValueError('NIL model transition must begin on a new calendar snapshot date')
  if old_release and new_release and old_release!=new_release:
   # Never silently overwrite a dated old-method snapshot on the same day
   # as a release switch. Recalibration starts on a NEW immutable date.
   if (manifest.get('dates') or []) and day<=(manifest['dates'][-1]) and not any(
       x.get('date')==day and x.get('toRelease')==new_release
       for x in (manifest.get('modelTransitions') or [])):
    raise ValueError('NIL model transition must begin on a new calendar snapshot date')
   events=manifest.setdefault('modelTransitions',[])
   if any(x.get('date')==day and x.get('toRelease')==new_release for x in events):
    pass # same-day idempotence
   else:
    if events and day<=events[-1].get('date',''):
     raise ValueError('Model transition dates cannot be backfilled')
    events.append({'date':day,'fromRelease':old_release,'toRelease':new_release,
                   'reason':'IN_SEASON_NIL_MODEL_RECALIBRATION',
                   'shortPeriodComparisonPolicy':'NOT_COMPARABLE_ACROSS_VERSION'})

 updated=sum(1 for row in entries.values() if row.get('status')=='UPDATED' and int(row.get('games') or 0)>0)
 if day<=anchor['asOf']:
  if updated:raise ValueError('Cannot record season evidence before/at frozen baseline date')
  print('Baseline date; no in-season stock snapshot written');return {'appended':False,'updated':0}
 if not updated:
  print('No actual current-season model evidence; no stock snapshot written');return {'appended':False,'updated':0}
 dates=manifest.get('dates') or []
 if dates and day<dates[-1]:raise ValueError('Historical snapshots cannot be backfilled or rewritten silently')
 month=day[:7];file=root/(month+'.json')
 shard=load(file) if file.exists() else {'schemaVersion':1,'season':2027,'month':month,'dates':[],'byESPNId':{}}
 if shard['season']!=2027 or shard['month']!=month:raise ValueError('Invalid month shard')
 sdates=shard['dates'];byid=shard['byESPNId'];new_date=day not in sdates
 if sdates and day<sdates[-1]:raise ValueError('Cannot rewrite past daily rows')
 if new_date:
  sdates.append(day)
  for vals in byid.values():vals.append(None)
 idx=len(sdates)-1
 for id,row in entries.items():
  vals=byid.get(id)
  if vals is None:vals=[None]*len(sdates);byid[id]=vals
  if len(vals)!=len(sdates):raise ValueError('Invalid monthly series length')
  vals[idx]=row['value']
 # Missing ID for this date stays null, rather than inheriting yesterday's value.
 for id,vals in byid.items():
  if len(vals)!=len(sdates):raise ValueError('Invalid monthly alignment')
 if new_date:
  if dates and day<=dates[-1]:raise ValueError('Manifest/shard disagree about latest date')
  manifest['dates'].append(day)
 if month not in manifest['months']:manifest['months'].append(month)
 if manifest['months']!=sorted(manifest['months']):raise ValueError('Unordered monthly shards')
 manifest['latestDate']=day
 manifest['baselineAsOf']=anchor['asOf']
 manifest['lastSourceGeneratedAt']=payload['generatedAt']
 # Validate entire candidate output BEFORE touching any durable file.
 if not all(isinstance(v,list) and len(v)==len(sdates) for v in byid.values()):raise ValueError('Bad history matrix')
 save(file,shard);save(manifest_path,manifest)
 print(f'History recorded {day}: {len(entries)} prices; {updated} current-season updates; monthly dates {len(sdates)}')
 return {'appended':True,'date':day,'count':len(entries),'updated':updated}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--new',required=True);p.add_argument('--root',default='published/stock_watch');p.add_argument('--as-of');p.add_argument('--previous-model');a=p.parse_args();record(a.new,a.root,a.as_of,a.previous_model)
