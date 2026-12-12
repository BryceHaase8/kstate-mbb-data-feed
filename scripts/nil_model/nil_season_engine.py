#!/usr/bin/env python3
"""NIL Estimation Model: verified V4 dollar anchor, relative in-season publisher.

The fitted CatBoost model (market-price proxy distilled from V4) must remain PRIVATE.
Only ID-keyed, source-versioned predictions may be published to the site's public feed.
The *prior* is frozen once at launch from 2025-26 (or latest completed) stats;
current-season updates are calculated independently from that fixed prior.

The exposure weights below are a transparent INITIAL policy, not a historically
calibrated optimum. Staff can inspect or change them after real checkpoint testing.
"""
from __future__ import annotations
import re,argparse, hashlib, json, math, pathlib, datetime, sys
import joblib
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import features as old
from season_features import enrich, make_catboost_row
from cold_start import cold_start_reference, cold_start_relative_update
from d1_box_evidence import load as load_verified_d1_evidence
MODEL=HERE/'nil_estimation_model_core_shadow.joblib'
RELEASE='nil-v4-relative-v3-adaptive-guard-d1-verified-v1-2026-12-06'
FLOOR=20_000
FULL_GAMES=30
STATS=('pts','reb','ast','stl','blk','tov','pf','oreb','dreb','fga','two_pa','three_pa','fta')
MAKES=('two_pm','three_pm','ftm')

def num(x,default=0.):
 try:
  v=float(x);return v if math.isfinite(v) else default
 except (ValueError,TypeError):return default

def clamp(v,lo,hi):return max(lo,min(hi,v))

def weighted(a,b,w):return a*(1-w)+b*w

def hold_preseason_if_tiny_evidence(baseline,candidate,weight):
 # A PRESEASON_BASELINE label must carry the exact frozen opening dollars.
 # One-minute appearances can produce tiny model movements below the
 # existing 0.005 threshold; those must not be published as price changes.
 return (baseline,'PRESEASON_BASELINE') if weight<=.005 else (candidate,'UPDATED')

def past_seasons(entry,year):
 return sorted([r for r in entry.get('seasons',[]) if int(num(r.get('season'))) <year and num(r.get('gp'))>0],key=lambda r:int(r['season']),reverse=True)

def get_player_season(entry,year):
 # Prefer explicit season row, not latest when a player has DNP or is missing.
 rows=[r for r in entry.get('seasons',[]) if int(num(r.get('season'))) ==year]
 if rows:return rows[-1]
 latest=entry.get('latest') or {}
 return latest if int(num(latest.get('season'))) ==year else None

def context_for_year(history,year,team_id, current_team=None):
 if year==2027:return (current_team or {}).get(str(team_id))
 return (((history.get('teams') or {}).get(str(year)) or {}).get('teams') or {}).get(str(team_id))

def score_model(model_asset,row,all_prior,season,team):
 feat=enrich(old.feat(row,all_prior,team),row,all_prior,season,team)
 xx=[make_catboost_row(feat,model_asset['features'])]
 pred=model_asset['student'].predict(xx) if model_asset.get('type')=='catboost' else model_asset['student'].predict([feat])
 raw=math.exp(float(pred[0]))
 if not math.isfinite(raw):raise ValueError('Nonfinite model prediction')
 return int(round(clamp(raw,FLOOR,20_000_000)))

def blended_shooting(makes,attempts,prev_pct,pseudo_attempts,league_pct):
 baseline=clamp(prev_pct if prev_pct is not None else league_pct,.04,.96)
 return clamp((max(0,num(makes))+baseline*pseudo_attempts)/(max(0,num(attempts))+pseudo_attempts),.02,.98)

def preview_rates(cur,prior):
 """Stabilized per-30 rates, with stat-specific priors.

 Rate evidence must not be shrunk twice with a 260-minute blanket prior:
 at 900 current minutes scoring volume should predominantly reflect this season.
 Shooting *accuracy* has its own attempt prior, preserving genuine uncertainty.
 These are preseason policy constants, not price-optimized market parameters.
 """
 cm=num(cur.get('minutes'));pm=num(prior.get('minutes'))
 fallback={ 'pts':9.,'reb':4.5,'ast':2.,'stl':1.,'blk':.5,'tov':1.5,'pf':2.,'oreb':1.,'dreb':3.5,
           'fga':9.,'two_pa':6.,'three_pa':3.,'fta':3. }
 # Faster-changing activity, usage, and scoring volume than scarce defensive events.
 prior_equivalent_minutes={'pts':85,'reb':110,'ast':130,'stl':190,'blk':190,
          'tov':120,'pf':125,'oreb':130,'dreb':110,'fga':90,
          'two_pa':95,'three_pa':115,'fta':115}
 z={}
 for k in STATS:
  pr=num(prior.get(k))*30/pm if pm>0 else fallback[k]
  cu=num(cur.get(k))*30/cm if cm>0 else pr
  pseudo=prior_equivalent_minutes[k]*(1 if pm>=150 else .55)
  weight=cm/(cm+pseudo) if cm>0 else 0.
  z[k]=clamp(weighted(pr,cu,weight),0,100 if k=='pts' else 40)
 z['fga']=z['two_pa']+z['three_pa']
 def pct(row,pmk,ak,field,fallback):
  a=num(row.get(ak));p=num(row.get(pmk))
  if a>0:return clamp(p/a,0,1)
  val=row.get(field);return clamp(num(val,fallback),0,1)
 prior_2=pct(prior,'two_pm','two_pa','two_pt_pct',.51) if pm>=60 else .51
 prior_3=pct(prior,'three_pm','three_pa','three_pt_pct',.34) if pm>=60 else .34
 prior_f=pct(prior,'ftm','fta','ft_pct',.72) if pm>=60 else .72
 # Ability priors are stronger for scarce events than volume/rates; at 30 games
 # these can still reflect a mature prior, which is the intended Bayesian logic.
 z['two_pct']=blended_shooting(cur.get('two_pm'),cur.get('two_pa'),prior_2,65 if pm>=150 else 35,.51)
 z['three_pct']=blended_shooting(cur.get('three_pm'),cur.get('three_pa'),prior_3,80 if pm>=150 else 45,.34)
 z['ft_pct']=blended_shooting(cur.get('ftm'),cur.get('fta'),prior_f,40 if pm>=150 else 20,.72)
 z['pts']=2*z['two_pa']*z['two_pct']+3*z['three_pa']*z['three_pct']+z['fta']*z['ft_pct']
 return z

def player_weight(gp,minutes,prior_minutes,prior_games):
 """Nonlinear Bayesian-style evidence gate with both GP and MPG.

 For an established returner: 30 x 30 MPG ~=91% new-season direct NIL
 weight, 30 x 6 MPG ~=79%. Each appearance matters even at low minutes,
 without treating one 30-minute appearance as a full-season breakout.
 A more uncertain preseason baseline (weak prior playing time) relaxes K.
 This is an explicit policy, not a learned posterior or market calibration.
 """
 gp=num(gp);minutes=num(minutes)
 if gp<=0 or minutes<=0:return 0.,0.
 average=clamp(minutes/gp,0,42)
 effective=gp*(.40+.60*clamp(average/22,0,1.55)**.75)
 prior_strength=8.5 if prior_minutes>=300 and prior_games>=12 else 6.5 if prior_minutes>=90 else 5.5
 exponent=1.65
 evidence=effective**exponent
 weight=evidence/(evidence+prior_strength**exponent)
 return clamp(weight,0,.999),effective

def cold_start_weight(gp,minutes):
 """Extra first-game protection without delaying evidence by game 30.

 An NCAA debut carries more noise than an established player's 25th game.
 The gate goes from ~2% evidence in game one to ~91% after 30 x 30 MPG.
 """
 raw,effective=player_weight(gp,minutes,350,20)
 protective=1-.45*math.exp(-max(0,num(gp)-1)/3.)
 return raw*protective,effective

def stabilized_virtual_season(cur, prior, year,team_games=None):
 gp=num(cur.get('gp'));m=num(cur.get('minutes'))
 if gp<1 or m<=0:raise ValueError('Current player has no minutes')
 prior_m=num(prior.get('minutes')); prior_g=num(prior.get('gp'))
 old_role=clamp(prior_m/prior_g if prior_g>0 else 9,0,40)
 # Minutes in verified *appearances* measure on-court role. Team DNPs can
 # be injury/eligibility-related and do not by themselves prove benching.
 # We intentionally do not divide minutes by team games without a validated
 # availability/rotation designation for every missed game.
 observed_role=clamp(m/gp,0,40)
 role_w=1-math.exp(-gp/(4.5 if prior_m>=150 else 3.5))
 role_mpg=clamp(weighted(old_role,observed_role,role_w),0,40)
 rates=preview_rates(cur,prior)
 v={'season':year,'seasonLabel':f'{year-1}-{str(year)[-2:]}',
    'name':cur.get('name') or prior.get('name'), 'team':cur.get('team') or prior.get('team'),
    'teamId':cur.get('teamId'),'position':cur.get('position') or prior.get('position'),
    'gp':FULL_GAMES,'gs':FULL_GAMES*weighted(num(prior.get('gs'))/max(1,prior_g),num(cur.get('gs'))/gp,role_w),
    'minutes':FULL_GAMES*max(.1,role_mpg),'mpg':role_mpg}
 for k in STATS:
  v[k]=rates[k]*v['minutes']/30
 v['fga']=v['two_pa']+v['three_pa']
 v['two_pm']=v['two_pa']*rates['two_pct'];v['three_pm']=v['three_pa']*rates['three_pct']
 v['fgm']=v['two_pm']+v['three_pm'];v['ftm']=v['fta']*rates['ft_pct']
 v['pts']=2*v['two_pm']+3*v['three_pm']+v['ftm']
 for k,tot in [('ppg','pts'),('rpg','reb'),('apg','ast')]:v[k]=v[tot]/FULL_GAMES
 v['two_pt_pct']=rates['two_pct'];v['three_pt_pct']=rates['three_pct'];v['ft_pct']=rates['ft_pct']
 v['efg_pct']=(v['fgm']+.5*v['three_pm'])/v['fga'] if v['fga'] else None
 v['ts_pct']=v['pts']/(2*(v['fga']+.44*v['fta'])) if (v['fga']+.44*v['fta'])>0 else None
 v['fg_pct']=v['fgm']/v['fga'] if v['fga'] else None
 return v,role_w

def comparable_virtual_reference(prior, year, current_team_id):
 """Season-equivalent COUNTERFACTUAL based solely on pre-season player production.

 The current and reference predictions share the same model, target season,
 current team rating and historical seasons. Only new basketball evidence
 changes their ratio; model-level price-scale disagreement cannot move V4.
 """
 if num(prior.get('gp')) <= 0 or num(prior.get('minutes')) <= 0:
  raise ValueError('Cannot construct a preseason reference without verified prior')
 neutral, _ = stabilized_virtual_season(prior,prior,year)
 neutral['teamId'] = current_team_id
 return neutral

def relative_limit_for_role(current, prior, gp, minutes):
 """Permit broader bounded evidence when current role or scoring changes materially.

 Preserves the old 4x bound for short/stable samples. The auxiliary-model
 limit is NOT a multiplier on the frozen dollar anchor: GP/minutes evidence
 still shrinks changes to a small fraction early in the season.
 """
 if num(gp)<5 or num(minutes)<90:return 4.
 prior_mpg=num(prior.get('mpg'))
 current_mpg=num(current.get('mpg'))
 prior_ppg=num(prior.get('ppg'))
 current_ppg=num(current.get('ppg'))
 return 12. if abs(current_mpg-prior_mpg)>=6 or abs(current_ppg-prior_ppg)>=5 else 4.


def relative_v4_update(v4, auxiliary_now, auxiliary_reference, w, *, cap=4.):
 """Safe frozen-anchor update without an all-or-nothing fourfold rejection.

 Exactly legacy math below 4x. Above 4x, smoothly saturate to a role-aware
 4x/12x auxiliary limit, symmetrically for increases and decreases. This
 avoids publishing arbitrary extreme model extrapolations or resetting prices.
 """
 base=num(v4);cur=num(auxiliary_now);reference=num(auxiliary_reference)
 if min(base,cur,reference)<=0:raise ValueError('Missing or nonpositive relative pricing input')
 if not 0<=w<1:raise ValueError('Invalid evidence weight')
 if not 4<=cap<=12:raise ValueError('Invalid relative evidence cap')
 raw_log=math.log(cur/reference)
 start=math.log(4.)
 if abs(raw_log)<=start:bounded_log=raw_log
 elif cap==4:bounded_log=math.copysign(start,raw_log)
 else:
  width=math.log(cap)-start
  bounded_log=math.copysign(start+width*math.tanh((abs(raw_log)-start)/width),raw_log)
 return int(round(clamp(base*math.exp(w*bounded_log),FLOOR,20_000_000)))


def load_last_valid_stock_prices(history_root, baselines, asof, late_entrants_file=None, opening_corrections_file=None):
 """Read-only ID-matched fallback from previously published historical prices.

 These snapshots have passed the original publisher guards. Skips technical
 reset-to-baseline entries; never backdates late entrants or opening reviews.
 Does not modify, overwrite, or recalculate a historical Stock Watch snapshot.
 """
 if not history_root:return {}
 root=pathlib.Path(history_root)
 manifest=json.loads((root/'manifest_2027.json').read_text())
 if manifest.get('season')!=2027 or manifest.get('schemaVersion')!=1:
  raise ValueError('Invalid Stock Watch history manifest')
 minimum={}
 for filename in (late_entrants_file,opening_corrections_file):
  if not filename:continue
  doc=json.loads(pathlib.Path(filename).read_text())
  if doc.get('season')!=2027:raise ValueError('Incorrect opening baseline season')
  for pid,entry in (doc.get('byESPNId') or {}).items():
   day=entry.get('effectiveDate')
   if isinstance(day,str):minimum[str(pid)]=max(minimum.get(str(pid),'0000-00-00'),day)
 latest={}
 for month in sorted(manifest.get('months') or []):
  shard=json.loads((root/(month+'.json')).read_text())
  dates=shard.get('dates') or []
  if shard.get('season')!=2027 or shard.get('month')!=month:
   raise ValueError('Incorrect Stock Watch history shard '+month)
  for pid,prices in (shard.get('byESPNId') or {}).items():
   prior=baselines.get(str(pid))
   if prior is None:continue
   if len(prices)!=len(dates):raise ValueError('Misaligned Stock Watch history '+month)
   for day,price in zip(dates,prices):
    if day>asof or day<minimum.get(str(pid),'0000-00-00'):continue
    if type(price) is int and FLOOR<=price<=20_000_000 and price!=prior:
     if str(pid) not in latest or day>latest[str(pid)][1]:
      latest[str(pid)]=(price,day)
 return latest


def hold_last_valid_price(pid, baseline, previous, history):
 """Get last previously validated price (or frozen baseline if none exists)."""
 if baseline is None:return None,None
 old=(previous.get('byESPNId') or {}).get(str(pid))
 if (old and old.get('preseason')==baseline
     and old.get('status') in ('UPDATED','HELD_LAST_VALID')
     and type(old.get('value')) is int and FLOOR<=old['value']<=20_000_000):
  # A held price's original evidence date must survive subsequent holds.
  source_day=old.get('holdSourceDate') if old.get('status')=='HELD_LAST_VALID' else None
  return old['value'],source_day or str(previous.get('generatedAt') or '')[:10]
 if str(pid) in history:return history[str(pid)]
 return baseline,None


def verified_context(x,year,asof):
 # Only signed-off schema/stage. Preseason forecast intentionally allowed.
 if x.get('season')!=year or not isinstance(x.get('teams'),list) or not 300<=len(x['teams'])<=400:
  raise ValueError('Season team context does not match or has too few teams')
 t=str(x.get('retrievedAtUTC') or '')[:10]
 if not t or t>asof:raise ValueError('Team context must predate scoring as-of date')
 out={}
 for row in x['teams']:
  id=str(row.get('espnTeamId') or '')
  if id.isdigit() and num(row.get('rank'))>0:
   out[id]={'rank':row['rank'],'rankTotal':len(x['teams']),'conference':row.get('conference'),'adjEM':row.get('adjEM')}
 if len(out)<300:raise ValueError('Insufficient ESPN-team identity coverage')
 return out

def run(players_file,archived_context_file, current_context_file, asof,output, min_coverage=0.5, team_games_file=None, preseason_anchor_file=None, late_entrants_file=None, opening_corrections_file=None, previous_model_file=None, stock_history_root=None, d1_game_logs_dir=None):
 # When publishable source is from the future, fail instead of constructing
 # fake historical checkpoints from full-season aggregates.
 asof=datetime.date.fromisoformat(asof).isoformat()
 payload=json.loads(pathlib.Path(players_file).read_text()); historic=json.loads(pathlib.Path(archived_context_file).read_text())
 if payload.get('schemaVersion') not in (1,2,3):raise ValueError('Unknown factual schema')
 generated=str(payload.get('generatedAt') or '')[:10]
 if not generated or generated>asof:raise ValueError('Factual stats are not a verified as-of snapshot')
 # Once current-season games exist, do not quietly issue fresh NIL prices
 # using a stale national snapshot. During preseason an archived source can
 # remain valid without falsely claiming current games have arrived.
 if int(payload.get('latestSeason') or 0)>=2027 and (datetime.date.fromisoformat(asof)-datetime.date.fromisoformat(generated)).days>3:
  raise ValueError('Current season ESPN box feed is stale (>3 days)')
 newctx=None
 if current_context_file:
  ctx_data=json.loads(pathlib.Path(current_context_file).read_text());newctx=verified_context(ctx_data,2027,asof)
  if int(payload.get('latestSeason') or 0)>=2027:
   rating_date=str(ctx_data.get('retrievedAtUTC') or '')[:10]
   if (datetime.date.fromisoformat(asof)-datetime.date.fromisoformat(rating_date)).days>7:
    raise ValueError('Current-season team-strength feed is stale (>7 days)')
 if int(payload.get('latestSeason') or 0)>=2027 and newctx is None:
  raise ValueError('Current-season scoring requires matching team-strength data')
 games={}
 if team_games_file:
  raw=json.loads(pathlib.Path(team_games_file).read_text())
  if int(raw.get('season') or 0)!=2027 or str(raw.get('asOf') or '')[:10]>asof:
   raise ValueError('Verified team-game counts have wrong season/date')
  games={str(k):int(v) for k,v in raw.get('teamGames',{}).items() if str(k).isdigit() and 0<=int(v)<=40}
 # The immutable preseason reference is the authoritative prior. Recalculating
 # last season's value from a subsequently expanded/corrected ESPN data feed
 # would create artificial Stock Watch changes even before the new season.
 frozen={}
 if preseason_anchor_file:
  anchor=json.loads(pathlib.Path(preseason_anchor_file).read_text())
  if anchor.get('schemaVersion')!=1 or anchor.get('season')!=2027 or len(anchor.get('byESPNId') or {})<1000:
   raise ValueError('Missing or incorrect immutable preseason anchor')
  frozen={str(k):int(v) for k,v in anchor['byESPNId'].items()}
  if any(v<FLOOR or v>20_000_000 for v in frozen.values()):raise ValueError('Invalid frozen baseline price')
 # Distinguish original returning-player V4 from independently verified HS
 # baselines without using names in-season. No Torvik player data is needed.
 anchor_meta={}
 if preseason_anchor_file:
  locked=json.loads(pathlib.Path(preseason_anchor_file).read_text())
  composition=locked.get('composition') or {}
  # Compare legacy components against their ORIGINAL 6057 price snapshot,
  # then validate any explicitly approved first-game-free opening rebase.
  # A supervised opening correction is not in-season stock appreciation.
  frozen_original=frozen
  market_review={}
  if composition.get('internationalProfessionalReviewed')==12:
   original=json.loads((pathlib.Path(preseason_anchor_file).parent/'preseason_2027_pre_international_20261027.json').read_text())
   approved=json.loads((pathlib.Path(preseason_anchor_file).parent/'international_pro_2027_market_priors.json').read_text())
   market_review=approved.get('byESPNId') or {}
   old_review=approved.get('sourceBaselineByESPNId') or {}
   original_prices=original.get('byESPNId') or {}
   # For multi-stage preseason reviews, validate staff's 12 against their
   # own frozen checkpoint, then separately audit the new 22 below.
   first_stage_prices=frozen
   if composition.get('top100NoncollegeReviewed')==22:
    first_stage=json.loads((pathlib.Path(preseason_anchor_file).parent/'preseason_2027_before_top100_20261027.json').read_text())
    first_stage_prices=first_stage.get('byESPNId') or {}
   if (original.get('season')!=2027 or original.get('playerCount')!=6057 or
       len(frozen)!=6057 or len(market_review)!=12 or len(old_review)!=12 or
       set(market_review)!=set(old_review) or
       any(pid not in original_prices or original_prices[pid]!=old_review[pid] for pid in market_review) or
       any(first_stage_prices.get(pid)!=(market_review[pid] if pid in market_review else price) for pid,price in original_prices.items())):
    raise ValueError('Reviewed preseason prices changed identities or non-reviewed baseline values')
   frozen_original=original_prices
  if composition.get('originalV4')==3052 and composition.get('originalRookie')==1420:
   rookie_data=json.loads((pathlib.Path(preseason_anchor_file).parent/'freshman_preseason_2027_candidate.json').read_text())
   rookie_ids=rookie_data.get('byESPNId') or {}
   if len(rookie_ids)!=1420 or any(frozen_original.get(pid)!=amount for pid,amount in rookie_ids.items()):
    raise ValueError('Frozen rookie baseline does not match independently verified site-derived rookie prices')
   anchor_meta={pid:'FRESHMAN_HS' for pid in rookie_ids}
   other=json.loads((pathlib.Path(preseason_anchor_file).parent/'roster_other_preseason_2027_candidate.json').read_text())
   other_ids=other.get('byESPNId') or {}
   sources=other.get('methodByESPNId') or {}
   if (composition.get('otherExisting')!=1538 or len(other_ids)!=1538 or
       any(frozen_original.get(pid)!=price for pid,price in other_ids.items())):
    raise ValueError('Frozen roster-only prices do not match their verified source')
   for pid,price in other_ids.items():
    provenance=sources.get(pid)
    if provenance not in ('LEGACY_MODEL_PRESEASON_PRESERVED','SITE_UNMODELED_PROVISIONAL_50000'):
     raise ValueError('Unknown roster-only NIL baseline provenance')
    if provenance=='SITE_UNMODELED_PROVISIONAL_50000' and price!=50000:
     raise ValueError('An unmodeled provisional price changed from site-approved $50K placeholder')
    anchor_meta[pid]=provenance
    # Late ESPN roster audit adds 47 exact IDs without modifying the 6010
    # original preseason anchors. Newcomers without prior ESPN statistics
    # receive low-confidence V4-team-cohort proxy prices, NOT original V4.
    addendum_count=int(composition.get('rosterAddendum') or 0)
    if addendum_count:
     overlay=json.loads((pathlib.Path(preseason_anchor_file).parent/'roster_2027_new_id_v4_proxy_addendum.json').read_text())
     additional=overlay.get('byESPNId') or {}
     add_methods=overlay.get('methodByESPNId') or {}
     v4_original=json.loads((pathlib.Path(preseason_anchor_file).parent/'v4_preseason_2027_candidate.json').read_text()).get('byESPNId',{})
     original_ids=set(v4_original)|set(rookie_ids)|set(other_ids)
     if (addendum_count!=47 or len(additional)!=47 or len(add_methods)!=47 or
         set(additional)!=set(add_methods) or set(additional)&original_ids or
         len(frozen)!=len(original_ids)+47):
      raise ValueError('2027 roster supplement identity overlap or completeness error')
     if (sum(k=='V4_HISTORICAL_AUXILIARY_FROZEN' for k in add_methods.values())!=9 or
         sum(k=='V4_TEAM_COHORT_PROXY_NO_STATS' for k in add_methods.values())!=38 or
         any(frozen_original.get(pid)!=val for pid,val in additional.items())):
      raise ValueError('2027 roster supplement price/method misattribution')
     anchor_meta.update(add_methods)
   for pid in market_review:
    anchor_meta[pid]='INTERNATIONAL_PRO_PRESEASON_REVIEWED'
   # Second independently sourced 2027 preseason-only rebase. We must
   # preserve the user's 12 reviewed professional prices AND every other
   # pre-existing anchor, and disallow made-up college records.
   if composition.get('top100NoncollegeReviewed'):
    before=json.loads((pathlib.Path(preseason_anchor_file).parent/'preseason_2027_before_top100_20261027.json').read_text())
    proposal=json.loads((pathlib.Path(preseason_anchor_file).parent/'international_top100_noncollege_2027_priors.json').read_text())
    original_top=before.get('byESPNId') or {}
    proposed_top=proposal.get('byESPNId') or {}
    earlier_top=proposal.get('sourceBaselineByESPNId') or {}
    # The separately approved staff corrections are a third checkpoint.
    # Verify the earlier 22 against the frozen PRE-staff snapshot.
    after_top=frozen
    if composition.get('internationalStaffReviewed')==16:
     staged=json.loads((pathlib.Path(preseason_anchor_file).parent/'preseason_2027_before_staff_20261027.json').read_text())
     after_top=staged.get('byESPNId') or {}
    if (composition.get('top100NoncollegeReviewed')!=22 or
        len(original_top)!=6057 or len(after_top)!=6057 or
        len(proposed_top)!=22 or set(proposed_top)!=set(earlier_top) or
        set(proposed_top)&set(market_review) or
        any(original_top.get(pid)!=value for pid,value in earlier_top.items()) or
        any(after_top.get(pid)!=(proposed_top[pid] if pid in proposed_top else previous)
            for pid,previous in original_top.items())):
     raise ValueError('Noncollege international preseason rebase changed unrelated prices or identity')
    for pid in proposed_top:
     anchor_meta[pid]='INTERNATIONAL_NONCOLLEGE_RESEARCH_PRIOR'
    if composition.get('internationalStaffReviewed'):
     root=pathlib.Path(preseason_anchor_file).parent
     before_staff=json.loads((root/'preseason_2027_before_staff_20261027.json').read_text())
     staff_final=json.loads((root/'international_top100_staff_review_20271027.json').read_text())
     previous=before_staff.get('byESPNId') or {}
     reviewed=staff_final.get('byESPNId') or {}
     source=staff_final.get('sourceBaselineByESPNId') or {}
     if (composition['internationalStaffReviewed']!=16 or staff_final.get('playerCount')!=16 or
         len(previous)!=6057 or len(frozen)!=6057 or set(frozen)!=set(previous) or
         len(reviewed)!=16 or set(reviewed)!=set(source) or
         set(reviewed)&set(market_review) or
         any(previous.get(pid)!=value for pid,value in source.items()) or
         any(frozen.get(pid)!=(reviewed[pid] if pid in reviewed else amount)
             for pid,amount in previous.items())):
      raise ValueError('Staff 16 opening review changed unapproved prices or ESPN identities')
     for pid in reviewed:
      anchor_meta[pid]=('INTERNATIONAL_PREVIOUS_COLLEGE_REDSHIRT_STAFF_REVIEWED'
                        if pid=='5312303' else 'INTERNATIONAL_STAFF_REVIEWED_PRESEASON')
 # New court-eligibility and roster entrants get their own dated opening price.
 # NEVER rewrite the 6,057 original preseason anchors or prior daily snapshots.
 if late_entrants_file:
  late_doc=json.loads(pathlib.Path(late_entrants_file).read_text())
  late_rows=late_doc.get('byESPNId') or {}
  if (late_doc.get('schemaVersion')!=1 or late_doc.get('season')!=2027
      or late_doc.get('policy')!='LATE_ADDITION_STAFF_APPROVED_OPENING_BASELINE_V1'
      or not isinstance(late_rows,dict)):
   raise ValueError('Invalid versioned late-entrant NIL baseline register')
  for pid,row in late_rows.items():
   value=row.get('value') if isinstance(row,dict) else None
   effective=row.get('effectiveDate') if isinstance(row,dict) else ''
   if (not str(pid).isdigit() or type(value) is not int
       or not FLOOR<=value<=20_000_000 or not isinstance(effective,str)
       or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',effective)
       or not str(row.get('playerName') or '').strip()
       or not str(row.get('teamId') or '').isdigit()):
    raise ValueError('Invalid or unmapped late entrant ESPN ID: '+str(pid))
   if pid in frozen:
    # Only two November 5 previously frozen roster entries may be rebased:
    # prior legacy model / unmodeled placeholders, never original V4 or HS.
    prior_kind=anchor_meta.get(pid)
    permitted=(pid in ('5180837','5313437')
      and row.get('baselineMigrationReason')=='STAFF_DIRECTED_NOV05_V4_ROSTER_REIDENTIFICATION'
      and str(row.get('approvedBy') or '').startswith('Staff direction in 2026-11-05 project chat:')
      and prior_kind in ('LEGACY_MODEL_PRESEASON_PRESERVED','SITE_UNMODELED_PROVISIONAL_50000')
      and row.get('sourcePreviouslyPublishedAnchorType')==prior_kind
      and type(row.get('sourcePreviouslyPublishedPreseason')) is int
      and row['sourcePreviouslyPublishedPreseason']==frozen[pid]
      and ((pid=='5180837' and prior_kind=='LEGACY_MODEL_PRESEASON_PRESERVED' and
            row.get('source')=='USER_SUPPLIED_V4_ORIGINAL_SCORER_TORVIK_2025_26')
        or (pid=='5313437' and prior_kind=='SITE_UNMODELED_PROVISIONAL_50000' and
            row.get('source')=='V4_TEAM_COHORT_PROXY_NO_VERIFIED_2025_26_STATS')))
    if not permitted:raise ValueError('Unauthorised frozen-price rebase '+str(pid))
   if effective<=asof:
    frozen[pid]=value
    anchor_meta[pid]='LATE_ENTRANT_BASELINE_2027'
 # Reviewed opening reappraisals are effective Bayesian priors, NOT edits
 # to the historically frozen 2026-10-27 cohort. Verify exact ID and old price.
 if opening_corrections_file:
  approved_opening=json.loads(pathlib.Path(opening_corrections_file).read_text())
  reviewed=approved_opening.get('byESPNId') or {}
  if (approved_opening.get('schemaVersion')!=1 or approved_opening.get('season')!=2027 or
      approved_opening.get('policy')!='STAFF_APPROVED_OPENING_PRICE_CORRECTIONS_V1' or
      not isinstance(reviewed,dict)):
   raise ValueError('Invalid reviewed opening price register')
  for pid,review in reviewed.items():
   prior_amount=review.get('sourceBaseline') if isinstance(review,dict) else None
   amount=review.get('value') if isinstance(review,dict) else None
   effective=review.get('effectiveDate') if isinstance(review,dict) else None
   if (not str(pid).isdigit() or not isinstance(review,dict) or
       type(prior_amount) is not int or type(amount) is not int or
       not FLOOR<=prior_amount<=20_000_000 or not FLOOR<=amount<=20_000_000 or
       frozen.get(pid)!=prior_amount or
       not isinstance(effective,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',effective) or
       not str(review.get('playerName') or '').strip() or
       not str(review.get('teamId') or '').isdigit() or
       review.get('reviewType')!='INTERNATIONAL_PRO_PRESEASON_STAFF_REVIEWED'):
    raise ValueError('Unverified reviewed opening NIL correction '+str(pid))
   if effective<=asof:
    frozen[pid]=amount
    anchor_meta[pid]='INTERNATIONAL_PRO_PRESEASON_STAFF_REVIEWED'
 previous=json.loads(pathlib.Path(previous_model_file).read_text()) if previous_model_file else {}
 if previous and (previous.get('season')!=2027 or previous.get('model')!='NIL Estimation Model'
                  or str(previous.get('generatedAt') or '')[:10]>asof):
  raise ValueError('Previous NIL model must be season-matched and not future-dated')
 last_valid=load_last_valid_stock_prices(stock_history_root,frozen,asof,late_entrants_file,opening_corrections_file)
 d1rows,d1qa=load_verified_d1_evidence(payload,d1_game_logs_dir) if d1_game_logs_dir else ({},None)
 asset=joblib.load(MODEL);allrows={};stats={'2026_based':0,'rookie_frozen_without_box':0,'older_season_based':0,'current_updated':0,'current_missing_context':0,'roster_without_prior':0,'no_prior_model':0,'current_without_2027':0,'bounded_relative_updates':0,'held_last_valid':0}
 for athlete,entry in sorted((payload.get('players') or {}).items()):
  if not str(athlete).isdigit():continue
  past=past_seasons(entry,2027)
  prior=None;prior_season=None;baseline=None
  for candidate in past:
   yr=int(candidate['season']); ctx=context_for_year(historic,yr,candidate.get('teamId'))
   if not ctx or num(ctx.get('rank'))<=0:continue
   try:baseline=score_model(asset,candidate,[p for p in past if int(p['season'])<yr],yr,ctx)
   except Exception:continue
   prior=candidate;prior_season=yr;break
  # Keep frozen first-season prices stable even when archived ESPN rows change.
  if str(athlete) in frozen:
   baseline=frozen[str(athlete)]
   if prior is None:
    # Archived statistical identity may be absent; keep the safe fallback.
    prior_season=None
  factual_current=get_player_season(entry,2027)
  current=d1rows.get(str(athlete)) if d1_game_logs_dir else factual_current
  if baseline is None:
   stats['roster_without_prior']+=1
   if not current:continue
  elif prior_season==2026:stats['2026_based']+=1
  else:stats['older_season_based']+=1
  score=baseline;current_price=None;reference_price=None;w=0;role_w=0;gp=num((current or {}).get('gp'));minutes=num((current or {}).get('minutes'))
  status='PRESEASON_BASELINE' if baseline else 'UNPRICED_NO_PRIOR'
  update_method='PRESEASON_ONLY';relative_guard=None;hold_date=None;hold_reason=None
  team_id=str((current or {}).get('teamId') or '')
  if current and gp>0 and minutes>0:
   if not newctx or team_id not in newctx:
    stats['current_missing_context']+=1
    score,hold_date=hold_last_valid_price(str(athlete),baseline,previous,last_valid)
    status='HELD_LAST_VALID' if hold_date and score!=baseline else 'MISSING_CURRENT_TEAM_CONTEXT'
    update_method='MISSING_CONTEXT_PRESERVED_LAST_VALID'
    hold_reason='MISSING_CURRENT_TEAM_CONTEXT'
    if status=='HELD_LAST_VALID':stats['held_last_valid']+=1
   else:
    # Historical priors are always factual. The separate cold-start
    # comparison profile is NEVER appended to past college seasons.
    cold=baseline is not None and prior is None
    reference=None
    if cold:
     reference=cold_start_reference(baseline,
       current.get('position') or entry.get('position') or (entry.get('latest') or {}).get('position'),
       2027,team_id)
     virtual,role_w=stabilized_virtual_season(current,reference,2027,games.get(team_id))
    else:
     if prior is None:prior={'gp':0,'minutes':0,'gs':0,'position':current.get('position')}
     virtual,role_w=stabilized_virtual_season(current,prior,2027,games.get(team_id))
    try:
     current_price=score_model(asset,virtual,past,2027,newctx[team_id])
     # Neutral expected GP/MPG are NOT historical games. The published
     # preseason dollar is an independent market prior, so its uncertainty
     # maps to the same 30-game ~91%-evidence target as a veteran.
     if cold:
      w,effective=cold_start_weight(gp,minutes)
     else:
      w,effective=player_weight(gp,minutes,num(prior.get('minutes')),num(prior.get('gp')))
     if baseline:
      if cold:
       reference_price=score_model(asset,reference,past,2027,newctx[team_id])
       score=cold_start_relative_update(baseline,current_price,reference_price,w)
       update_method='COLD_START_RELATIVE_V1'
      else:
       reference=comparable_virtual_reference(prior,2027,team_id)
       reference_price=score_model(asset,reference,past,2027,newctx[team_id])
       cap=relative_limit_for_role(current,prior,gp,minutes)
       raw_ratio=current_price/reference_price
       score=relative_v4_update(baseline,current_price,reference_price,w,cap=cap)
       relative_guard='ADAPTIVE_BOUNDED' if abs(math.log(raw_ratio))>math.log(4.) else 'WITHIN_LEGACY_4X'
       if relative_guard=='ADAPTIVE_BOUNDED':stats['bounded_relative_updates']+=1
       update_method='HISTORICAL_RELATIVE_V4'
      score,status=hold_preseason_if_tiny_evidence(baseline,score,w)
      if status=='PRESEASON_BASELINE':update_method='MINIMAL_EVIDENCE_PRESERVED_PRESEASON'
     elif gp>=5 and minutes>=100:
      # An ID absent from the verified 6057-price opening board can earn a
      # provisional prediction, but never invent a retroactive anchor.
      score=current_price;status='NEW_PLAYER_PROVISIONAL'
      update_method='UNANCHORED_PROVISIONAL'
     else:score=None;status='NEW_PLAYER_INSUFFICIENT_EVIDENCE'
     if score and status in ('UPDATED','NEW_PLAYER_PROVISIONAL'):
      stats['current_updated']+=1
    except Exception as exc:
     print('WARNING: NIL in-season update deferred for ESPN athlete '+str(athlete)+' (team '+team_id+'): '+repr(exc),file=sys.stderr,flush=True)
     # A true scoring failure must never create a false one-day price move.
     # Preserve the last ID-matched validated in-season price if available.
     score,hold_date=hold_last_valid_price(str(athlete),baseline,previous,last_valid)
     status='HELD_LAST_VALID' if hold_date and score!=baseline else ('PRESEASON_BASELINE' if baseline is not None else 'SCORING_ERROR')
     update_method='DEFERRED_MODEL_UPDATE_PRESERVED_LAST_VALID' if status=='HELD_LAST_VALID' else 'DEFERRED_MODEL_UPDATE_PRESERVED_PRIOR'
     hold_reason=type(exc).__name__
     if status=='HELD_LAST_VALID':stats['held_last_valid']+=1
     current_price=None;reference_price=None
  elif baseline:
   stats['current_without_2027']+=1
   previous_row=(previous.get('byESPNId') or {}).get(str(athlete)) or {}
   # A hold can itself have zero verified games. Do not reset its price
   # on the second or subsequent refresh with incomplete evidence.
   if (int(previous_row.get('games') or 0)>0 or
       previous_row.get('status')=='HELD_LAST_VALID' or str(athlete) in last_valid):
    score,hold_date=hold_last_valid_price(str(athlete),baseline,previous,last_valid)
    status='HELD_LAST_VALID' if hold_date and score!=baseline else 'PRESEASON_BASELINE'
    update_method='MISSING_GAME_EVIDENCE_PRESERVED_LAST_VALID'
    hold_reason='CURRENT_ESPN_GAME_DATA_MISSING'
    if status=='HELD_LAST_VALID':stats['held_last_valid']+=1
  if score is None:continue
  # No end-to-end website cash change if as-of fails. Prices published as
  # full replacement snapshot and can always be rolled back to V4 fallback.
  row={'value':int(score),'preseason':baseline,'currentOnly':current_price,'referenceOnly':reference_price,
   'season':2027,'priorSeason':prior_season,'games':int(gp),'minutes':round(minutes,2),
   'weight':round(w,5),'roleWeight':round(role_w,5),'status':status,'updateMethod':update_method,
   'evidenceGP':int(gp),'evidenceMPG':round(minutes/gp,2) if gp else 0,
   'anchorType':anchor_meta.get(str(athlete),'V4_OR_ARCHIVED_ESPN')}
  if d1_game_logs_dir and factual_current:
   row['evidenceScope']='D1_ONLY_BOX_VERIFIED' if current else 'D1_ONLY_UNVERIFIED_HELD'
   row['officialESPNGP']=int(factual_current.get('gp') or 0)
  if relative_guard:row['relativeGuard']=relative_guard
  if hold_reason:row.update(holdReason=hold_reason,holdSourceDate=hold_date)
  allrows[str(athlete)]=row
 # Incoming first-year athletes don't appear in historical player stats before
 # their actual debut. Publish their VERIFIED FROZEN BASELINE anyway, so
 # Stock Watch and the Player tab can use the same ESPN-ID reference.
 for pid,amount in frozen.items():
  if pid in allrows:continue
  if anchor_meta.get(pid) not in ('FRESHMAN_HS','LEGACY_MODEL_PRESEASON_PRESERVED','SITE_UNMODELED_PROVISIONAL_50000','V4_HISTORICAL_AUXILIARY_FROZEN','V4_TEAM_COHORT_PROXY_NO_STATS','INTERNATIONAL_PRO_PRESEASON_REVIEWED','INTERNATIONAL_NONCOLLEGE_RESEARCH_PRIOR','INTERNATIONAL_STAFF_REVIEWED_PRESEASON','INTERNATIONAL_PREVIOUS_COLLEGE_REDSHIRT_STAFF_REVIEWED','LATE_ENTRANT_BASELINE_2027','INTERNATIONAL_PRO_PRESEASON_STAFF_REVIEWED'):
   # Non-freshman orphan identities must not be filled with invented games.
   raise ValueError('Frozen V4 ESPN ID absent from the verified factual feed: '+pid)
  allrows[pid]={'value':amount,'preseason':amount,'currentOnly':None,'referenceOnly':None,
    'season':2027,'priorSeason':None,'games':0,'minutes':0,'weight':0,
    'roleWeight':0,'status':'PRESEASON_BASELINE','updateMethod':'PRESEASON_ONLY','evidenceGP':0,
    'evidenceMPG':0,'anchorType':anchor_meta[pid]}
  stats['rookie_frozen_without_box']+=int(anchor_meta.get(pid)=='FRESHMAN_HS')
 cover=stats['2026_based']+stats['older_season_based'];coverage=cover/max(1,len(payload.get('players') or {}))
 if cover<100 or coverage<min_coverage:raise ValueError(f'Baseline coverage unexpectedly low: {cover}/{len(payload.get("players") or {})}')
 out={'schemaVersion':1,'model':'NIL Estimation Model','release':RELEASE,'season':2027,
  'generatedAt':asof+'T00:00:00Z','factualGeneratedAt':payload.get('generatedAt'),
  'target':'open-market transfer NIL estimate; not actual compensation or asking price',
  'inputContext':'Frozen 2026-27 price anchor; factual 2026-27 ESPN results; veteran relative evidence or explicit nonhistorical newcomer reference',
  'policyVersion':3,'weightPolicy':'universal_newcomer_v1; nonlinear_games_and_minutes_1.65; veteran adaptive soft bounds 4x/12x; verified D1-only 2027 games; 30x30 ~91% evidence weight',
  'productionModelFrozen':True, 'playerCount':len(allrows),'byESPNId':allrows}
 dest=pathlib.Path(output);dest.parent.mkdir(parents=True,exist_ok=True)
 dest.write_text(json.dumps(out,separators=(',',':'))+'\n')
 def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest() if path else None
 manifest={'release':RELEASE,'asOf':asof,'count':len(allrows),'baseCoverage':coverage,'stats':stats,'d1QA':d1qa,
  'sha256':{'factual':sha(players_file),'historicalTeam':sha(archived_context_file),'currentTeam':sha(current_context_file),'teamGames':sha(team_games_file),'model':sha(MODEL),'frozenPreseason':sha(preseason_anchor_file),'lateEntrants':sha(late_entrants_file),'openingCorrections':sha(opening_corrections_file)},
  'safety':{'joins':'ESPN-ID only','liveStatsAsOfChecked':True,'currentTeamSeasonMatch':bool(current_context_file),'marketGroundTruthVerified':False,'liveSiteWrites':False}}
 (dest.parent/(dest.name+'.manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n')
 return manifest

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--factual',required=True);ap.add_argument('--archived-teams',required=True);ap.add_argument('--current-teams');ap.add_argument('--preseason-anchor');ap.add_argument('--as-of',required=True);ap.add_argument('--output',required=True);ap.add_argument('--team-games');ap.add_argument('--late-entrants');ap.add_argument('--opening-corrections');ap.add_argument('--previous-model');ap.add_argument('--stock-history-root');ap.add_argument('--d1-game-logs-dir');ap.add_argument('--min-coverage',type=float,default=.5)
 a=ap.parse_args();print(json.dumps(run(a.factual,a.archived_teams,a.current_teams,a.as_of,a.output,a.min_coverage,a.team_games,a.preseason_anchor,a.late_entrants,a.opening_corrections,a.previous_model,a.stock_history_root,a.d1_game_logs_dir),indent=2))
