#!/usr/bin/env python3
"""D-I-only NIL season input, verified against official ESPN player-season boxes.

Never changes the factual/career feed. If game-level rows fail to reconcile
to official season totals, the scorer holds its last validated NIL price.
Unknown opposing schools are NOT assumed D-I. No fuzzy identity matching.
"""
from __future__ import annotations
import collections,json,pathlib,re,unicodedata

FIELDS=['season','gameId','date','team','opponent','homeAway','teamScore','opponentScore',
        'started','minutes','pts','reb','ast','stl','blk','tov','pf','fgm','fga',
        'threePm','threePa','ftm','fta','oreb','dreb']
COUNTS={'gs':'started','minutes':'minutes','pts':'pts','reb':'reb','ast':'ast',
        'stl':'stl','blk':'blk','tov':'tov','pf':'pf','fgm':'fgm','fga':'fga',
        'three_pm':'threePm','three_pa':'threePa','ftm':'ftm','fta':'fta',
        'oreb':'oreb','dreb':'dreb'}
POSITIONS={source:FIELDS.index(source) for source in COUNTS.values()}

def norm(s):
 return re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFD',str(s or '').lower()).encode('ascii','ignore').decode()).strip()

def current_season(entry):
 return next((x for x in entry.get('seasons',[]) if x.get('season')==2027 and x.get('gp',0)>0),None)

def aggregate(season,raw,d1_names):
 """Return (verified season row, coverage) or (None, rejection reason)."""
 if not raw or len(raw)!=int(season.get('gp') or 0):return None,'game_count_mismatch'
 full=collections.Counter();d1=collections.Counter();played=0;outside=0;seen=set()
 for row in raw:
  if not isinstance(row,list) or len(row)!=len(FIELDS) or int(row[0])!=2027:
   return None,'invalid_game_log_row'
  gid=str(row[1])
  if not gid.isdigit() or gid in seen:return None,'duplicate_or_invalid_game_id'
  seen.add(gid)
  try:values={k:int(row[POSITIONS[src]] or 0) for k,src in COUNTS.items()}
  except (ValueError,TypeError):return None,'invalid_box_number'
  if any(x<0 for x in values.values()) or values['gs'] not in (0,1):
   return None,'negative_or_invalid_game_box'
  for k,v in values.items():full[k]+=v
  if norm(row[4]) in d1_names:
   played+=1
   for k,v in values.items():d1[k]+=v
  else:outside+=1
 for stat in COUNTS:
  official=float(season.get(stat) or 0)
  if abs(full[stat]-official)>(1 if stat=='minutes' else 0):
   return None,'box_'+stat+'_mismatch'
 if not played:return None,'no_di_games'
 out=dict(season);out.update(gp=played,gs=d1['gs'],minutes=d1['minutes'])
 for k in COUNTS:
  if k not in ('gs','minutes'):out[k]=d1[k]
 out['two_pm']=out['fgm']-out['three_pm']
 out['two_pa']=out['fga']-out['three_pa']
 if min(out['two_pm'],out['two_pa'])<0 or out['fgm']>out['fga'] or out['three_pm']>out['three_pa']:
  return None,'invalid_d1_shooting_totals'
 if out['minutes']<=0:return None,'no_di_minutes'
 gp=out['gp'];fga=out['fga'];fta=out['fta'];den=fga+.44*fta
 for dst,src in [('mpg','minutes'),('ppg','pts'),('rpg','reb'),('apg','ast'),
                 ('spg','stl'),('bpg','blk'),('topg','tov')]:out[dst]=out[src]/gp
 for dst,src in [('two_pa_pg','two_pa'),('three_pa_pg','three_pa'),('fta_pg','fta')]:out[dst]=out[src]/gp
 for dst,make,attempt in [('two_pt_pct','two_pm','two_pa'),('three_pt_pct','three_pm','three_pa'),
                          ('ft_pct','ftm','fta'),('fg_pct','fgm','fga')]:
  out[dst]=out[make]/out[attempt] if out[attempt] else None
 out['efg_pct']=(out['fgm']+.5*out['three_pm'])/fga if fga else None
 out['ts_pct']=out['pts']/(2*den) if den else None
 out['ast_to']=out['ast']/out['tov'] if out['tov'] else None
 out['two_attempt_share']=out['two_pa']/fga if fga else None
 out['three_attempt_share']=out['three_pa']/fga if fga else None
 return out,{'sourceGames':len(raw),'d1Games':played,'nonD1Games':outside,'d1Minutes':d1['minutes']}

def load(factual,shards_dir):
 root=pathlib.Path(shards_dir)
 names={norm(s.get('team')) for p in (factual.get('players') or {}).values()
        for s in (p.get('seasons') or []) if s.get('season')==2027 and s.get('team')}
 if len(names)<350:raise ValueError('Incomplete D-I school reference from official ESPN seasons')
 game_rows={}
 for n in range(128):
  file=root/('games_'+str(n).zfill(3)+'.json')
  doc=json.loads(file.read_text())
  if (doc.get('season')!=2027 or doc.get('modulo')!=128
      or doc.get('shard')!=n or doc.get('fields')!=FIELDS):
   raise ValueError('Missing or incorrect 2027 ESPN game-log shard '+str(n))
  for id,rows in (doc.get('players') or {}).items():
   if id.isdigit() and int(id)%128==n:
    game_rows[id]=[r for r in rows if int(r[0])==2027]
 result={};rejected=collections.Counter()
 qa={'sourcePlayers':0,'verifiedD1Players':0,'playersWithNonD1':0,'excludedNonD1PlayerGames':0}
 for id,p in (factual.get('players') or {}).items():
  season=current_season(p)
  if season is None:continue
  qa['sourcePlayers']+=1
  row,coverage=aggregate(season,game_rows.get(id),names)
  if row is None:
   rejected[coverage]+=1
   continue
  result[id]=row;qa['verifiedD1Players']+=1
  if coverage['nonD1Games']:
   qa['playersWithNonD1']+=1;qa['excludedNonD1PlayerGames']+=coverage['nonD1Games']
 return result,{'summary':qa,'rejected':dict(rejected),'d1Teams':len(names),
                'policy':'complete_espn_box_D1_only_never_fuzzy_opponents'}
