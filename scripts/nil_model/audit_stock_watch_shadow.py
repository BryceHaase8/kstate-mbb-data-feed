#!/usr/bin/env python3
"""Read-only, post-score cohort QA for a shadow NIL release.

Uses the fitted model's published-form output, but NEVER writes to public/.
Runs after the model is scored in a temporary GitHub Actions directory.
"""
import argparse
import collections
import json
import math
import pathlib
import statistics

EXAMPLES = {
    '5175357': 'Brock Vice',
    '4873086': 'Mercy Miller',
    '5185444': 'Spencer Ahrens',
    '5108060': 'Amani Lyles',
    '5243278': 'Kahmare Holmes',
    '5103590': 'Brandon Rechsteiner',
    '5311896': 'Ivan Kharchenkov',
    '5106254': 'Tamin Lipsey',
}
AUDIT_TOP100 = {'5175357', '4873086', '5185444', '5108060', '5103590'}
FLOOR = 20_000


def pct(values, q):
    values=sorted(values)
    if not values:return None
    pos=q*(len(values)-1)
    return round(values[math.floor(pos)]+(values[math.ceil(pos)]-values[math.floor(pos)])*(pos-math.floor(pos)),5)


def report(candidate_path, prior_path, factual_path, opening_path, corrections_path=None, entrants_path=None):
    new=json.loads(pathlib.Path(candidate_path).read_text())
    score_manifest=json.loads(pathlib.Path(str(candidate_path)+'.manifest.json').read_text())
    d1qa=score_manifest.get('d1QA')
    if not d1qa or d1qa.get('d1Teams',0)<350:
        raise ValueError('D-I-only verified model input is missing')
    summary=d1qa['summary']
    if summary['verifiedD1Players']<.75*summary['sourcePlayers']:
        raise ValueError('Insufficient reconciliation of D-I game logs to player season boxes')
    old=json.loads(pathlib.Path(prior_path).read_text())
    facts=json.loads(pathlib.Path(factual_path).read_text())
    opening=json.loads(pathlib.Path(opening_path).read_text())
    newrows=new.get('byESPNId') or {}
    oldrows=old.get('byESPNId') or {}
    anchor=dict(opening.get('byESPNId') or {})
    # Only exact staff-reviewed opening-price corrections may supersede
    # the original immutable October snapshot. The original stays unchanged.
    for filename in (corrections_path,entrants_path):
        if not filename:continue
        doc=json.loads(pathlib.Path(filename).read_text())
        if doc.get('season')!=2027:raise ValueError('Wrong season in approved opening register')
        for id,entry in (doc.get('byESPNId') or {}).items():
            if entry.get('effectiveDate','9999')<=new['generatedAt'][:10]:
                anchor[id]=entry['value']
    if new.get('season')!=2027 or new.get('policyVersion')!=3:
        raise ValueError('Wrong season or protected model version')
    if new.get('factualGeneratedAt')!=facts.get('generatedAt'):
        raise ValueError('Shadow source is not the latest verified ESPN factual snapshot')
    if len(newrows)<0.95*len(oldrows):
        raise ValueError('Unexpected NIL model coverage loss')
    broken_anchors=[id for id,opening_price in anchor.items() if id not in newrows or newrows[id].get('preseason')!=opening_price]
    for id,row in newrows.items():
        if row.get('updateMethod') in ('HISTORICAL_RELATIVE_V4','COLD_START_RELATIVE_V1'):
            if row.get('evidenceScope') != 'D1_ONLY_BOX_VERIFIED':
                raise ValueError('Published in-season value lacks verified D-I-only player game evidence: '+id)
    if broken_anchors:raise ValueError('Frozen preseason baseline changed: '+str(broken_anchors[:10]))
    methods=collections.Counter(r.get('updateMethod') for r in newrows.values())
    statuses=collections.Counter(r.get('status') for r in newrows.values())
    bounded=[id for id,r in newrows.items() if r.get('relativeGuard')=='ADAPTIVE_BOUNDED']
    current_changes=[]
    extreme_cases=[]
    held_cases=[]
    last_valid_movers=[]
    history_root=pathlib.Path(opening_path).parent
    history_manifest=json.loads((history_root/'manifest_2027.json').read_text())
    history_shards={month:json.loads((history_root/(month+'.json')).read_text())
                    for month in history_manifest.get('months',[])}
    def case_details(id,row,previous):
        p=facts['players'].get(id,{})
        season=next((s for s in p.get('seasons',[]) if s.get('season')==2027),{})
        prior=next((s for s in sorted(p.get('seasons',[]),key=lambda s:s.get('season',0),reverse=True)
                    if s.get('season',0)<2027 and s.get('gp',0)>0),{})
        return {'id':id,'name':p.get('name') or p.get('displayName') or (p.get('latest') or {}).get('name') or id,
                'team':season.get('team'),'priorMPG':prior.get('mpg'),'priorPPG':prior.get('ppg'),
                'officialGP':season.get('gp'),'currentMPG':season.get('mpg'),'currentPPG':season.get('ppg'),
                'opening':row.get('preseason'),'previous':previous.get('value'),'candidate':row.get('value'),
                'previousStatus':previous.get('status'),'previousMethod':previous.get('updateMethod'),
                'status':row.get('status'),'method':row.get('updateMethod'),'guard':row.get('relativeGuard'),
                'verifiedGP':row.get('evidenceGP'),'verifiedMPG':row.get('evidenceMPG'),
                'evidenceScope':row.get('evidenceScope'),'weight':row.get('weight'),
                'holdReason':row.get('holdReason'),'holdSourceDate':row.get('holdSourceDate')}
    def exact_historical_price(id,day):
        if not day or day not in history_manifest.get('dates',[]):return None
        shard=history_shards.get(day[:7],{})
        dates=shard.get('dates',[])
        prices=(shard.get('byESPNId') or {}).get(id,[])
        if day not in dates or len(prices)!=len(dates):return None
        return prices[dates.index(day)]
    unplayed_different=[]
    for id,row in newrows.items():
        previous=oldrows.get(id)
        if previous and previous.get('preseason') == row.get('preseason'):
            daily_ratio=row['value']/max(FLOOR,previous['value'])
            current_changes.append(math.log(daily_ratio))
            if abs(math.log(daily_ratio))>math.log(4):
                detail=case_details(id,row,previous)
                detail['ratio']=round(daily_ratio,5)
                extreme_cases.append(detail)
        if not row.get('games') and row.get('preseason') is not None and row['value']!=row['preseason'] and row.get('status')!='HELD_LAST_VALID':
            unplayed_different.append(id)
        if row.get('status')=='HELD_LAST_VALID' and previous and row['value']!=previous['value']:
            last_valid_movers.append(id)
            detail=case_details(id,row,previous)
            detail['historicalPriceAtSourceDate']=exact_historical_price(id,row.get('holdSourceDate'))
            if previous.get('status') in ('UPDATED','HELD_LAST_VALID') and previous.get('preseason')==row.get('preseason'):
                raise ValueError('Previously valid held price changed without evidence: '+id)
            if detail['historicalPriceAtSourceDate']!=row['value']:
                raise ValueError('Recovered held price cannot be reconciled to exact dated history: '+id)
            detail['recoveryVerified']=True
            held_cases.append(detail)
    if unplayed_different:raise ValueError('Player without appearances moved: '+str(unplayed_different[:10]))
    # A score rejection must not silently be labelled as a successful update.
    for id,row in newrows.items():
        if row.get('status')=='HELD_LAST_VALID':
            if not row.get('holdReason') or not row.get('holdSourceDate'):
                raise ValueError('Missing provenance for held price '+id)
    person={}
    for id,name in EXAMPLES.items():
        p=facts['players'].get(id,{})
        season=next((s for s in p.get('seasons',[]) if s.get('season')==2027),{})
        prior=next((s for s in sorted(p.get('seasons',[]),key=lambda s:s.get('season',0),reverse=True)
                    if s.get('season',0)<2027 and s.get('gp',0)>0),{})
        row=newrows.get(id,{})
        prev=oldrows.get(id,{})
        person[name]={'ESPN':id,'team':season.get('team'),'games':season.get('gp'),
            'mpg':season.get('mpg'),'ppg':season.get('ppg'),
            'priorMpg':prior.get('mpg'),'priorPpg':prior.get('ppg'),
            'preseason':row.get('preseason'),
            'oldPublishedPrice':prev.get('value'),'shadowPrice':row.get('value'),
            'changePct':round(100*(row['value']/row['preseason']-1),2) if row.get('preseason') else None,
            'guard':row.get('relativeGuard'),'holdReason':row.get('holdReason'),
            'method':row.get('updateMethod')}
    # Staff-priority reality checks. A private scorer must satisfy them rather
    # than silently deploying a new policy that still freezes obvious cases.
    assert person['Brock Vice']['shadowPrice']>1.5*person['Brock Vice']['preseason'], 'Brock still suppressed'
    assert person['Mercy Miller']['shadowPrice']>person['Mercy Miller']['preseason'], 'Mercy reset persists'
    assert person['Amani Lyles']['shadowPrice']<person['Amani Lyles']['preseason'], 'Amani role decline not recognized'
    failed_model_updates=sum(r.get('updateMethod')=='DEFERRED_MODEL_UPDATE_PRESERVED_LAST_VALID' for r in newrows.values())
    if failed_model_updates>70:
        raise ValueError('Too many actual scoring exceptions despite bounded model')
    daily_high=sum(abs(x)>math.log(4) for x in current_changes)
    if daily_high>max(6,int(len(current_changes)*.005)):
        raise ValueError('Fails existing daily >4x repricing publisher guard: '+str(daily_high))
    if pct([abs(x) for x in current_changes],.5)>=.12:
        raise ValueError('Fails existing median daily change guard')
    out={
        'asOf':new['generatedAt'][:10],
        'factualGeneratedAt':new['factualGeneratedAt'],
        'players':len(newrows),
        'frozenOpeningIDsVerified':len(anchor),
        'methods':dict(methods),'statuses':dict(statuses),
        'boundedRelativeUpdates':len(bounded),
        'd1EvidenceQA':d1qa,
        'dailyMedianAbsLogChange':pct([abs(x) for x in current_changes],.5),
        'dailyP95AbsLogChange':pct([abs(x) for x in current_changes],.95),
        'dailyOver4xPriceChange':daily_high,
        'heldPriceDifferentFromPrevious':len(last_valid_movers),
        'extremePriceCases':extreme_cases,
        'heldRecoveryCases':held_cases,
        'priorityPlayers':person,
        'marketGroundTruthVerified':False,
    }
    print(json.dumps(out,indent=2))
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--candidate',required=True)
    ap.add_argument('--previous',required=True)
    ap.add_argument('--factual',required=True)
    ap.add_argument('--opening',required=True)
    ap.add_argument('--opening-corrections')
    ap.add_argument('--late-entrants')
    a=ap.parse_args()
    report(a.candidate,a.previous,a.factual,a.opening,a.opening_corrections,a.late_entrants)
