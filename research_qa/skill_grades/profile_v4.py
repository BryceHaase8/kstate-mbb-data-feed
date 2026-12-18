"""Private scouting pilot. Run from this directory with daily_roles.py arguments."""
import json,re,sys,tempfile,subprocess
from collections import Counter
from pathlib import Path
from daily_publish import select,git,read,ROSTER
from archetype_v03 import load_inputs

from profile_support import enrich,history,fallback,shot_traits
from profile_events import extract
from profile_stability import choose,validate

def profile(row,raw,prior=None,g=None,previous=None,state=None):
    _,_,_,pos,height,*_=row
    sizes=re.findall(r'\d+',height or '')
    h=int(sizes[0])*12+int(sizes[1]) if len(sizes)==2 else 0
    base={'G':1.35,'PG':1,'SG':1.7,'F':3,'C':4}.get(pos,2.5)
    if 64<=h<=93:
        base=.5*base+.5*max(1,min(4,2.5+(h-79)*.34))
    m=raw['min']
    # Shrink event rates toward zero for sparse evidence. Never infer an
    # absence-based trait from an unreported Synergy field.
    v=Counter({k:40*n/(m+40) for k,n in raw.items()})
    interior=min(1,(v['screen']/14+v['post']/7+v['oreb']/5)/1.7)
    lead=min(1,(v['handler']/12+v['ast']/6)/1.6)
    role=base+min(1,m/120)*(.96*interior-(.25 if pos=="F" else .64)*lead)
    position=['Guard','Wing','Forward','Big'][sum(role>=x for x in (1.45,2.76,3.68))]
    if m<80 or sum(raw.get(k,0) for k in ('drive','spot','screen','cut','handler','post','transition'))<12:
        name=fallback(position,prior,raw)
        if state is not None:
            state.update(position=position,role=name,minutes=m,pending=None)
        return dict(position=position,archetype=name,traits=[])
    labels={}
    def offer(name,strength):
        if strength>=.85:labels[name]=strength
    def dominant(k,threshold):
        return v[k]/threshold
    if v['three']>=4 and v['three']>=.46*v['fga']:
        offer('Movement Shooter',min(v['movement3']/2.3,(v['offScreen']+v['handoff'])/1.35))
        offer('Spot-Up Shooter',min(v['stationary3']/2.1,v['spot']/4.4))
    if position in ('Guard','Wing'):
        offer('Playmaking '+position,min(v['ast']/3.8,(v['handlerPass']+v['drivePass'])/3))
        offer('Driving '+position,v['drive']/6)
        offer('Scoring '+position,min(v['fga']/12,v['dribble']/6))
        offer('Isolation '+position,v['iso']/1.65)
        offer('Shooting '+position,v['three']/6)
        if position=='Wing':
            offer('Slashing Wing',v['cut']/2)
            offer('Post-Up Wing',v['post']/2.5)
            offer('Connector Wing',v['ast']/3.2)
            offer('Rebounding Wing',v['oreb']/3)
        elif v['ast']>=3 and v['fga']>=10 and v['handler']>=5:
            offer('Combo Guard',1.16)
    else:
        if position=='Forward':

            offer('Driving Forward',v['drive']/4)
            offer('Scoring Forward',min(v['fga']/11,v['dribble']/3))
            offer('Slashing Forward',v['cut']/2)
            offer('Power Forward',v['post']/3)
        else:
            offer('Post Scorer',v['post']/4)
            offer('Rolling Big',v['roll']/10)
            offer('Pick-and-Pop Big',min(v['pop']/2.5,v['three']/2))
            offer('Rim Finishing Big',min((v['roll']+v['cut'])/7,v['cut']/2))
        offer('Passing '+position,min(v['ast']/2.6,(v['screenPass']+v['postPass']+v['drivePass'])/.85))
        offer('Rebounding '+position,v['oreb']/3.5)
        offer('Stretch Four' if position=='Forward' else 'Stretch Big',v['three']/4.5)
        offer('Inside-Out '+position,1.35*min(v['three']/3,v['post']/2))
    if not labels and v['spot']>=3 and v['three']>=3 and v['three']>=.42*v['fga']:
        offer('Floor Spacer',1)
    if not labels and position=='Guard' and v['handler']<2 and v['spot']+v['offScreen']+v['handoff']>=4:
        offer('Off-Ball Guard',1)
    traits=[]
    def tag(label,k,threshold,minimum=5,condition=True):
        if condition and raw.get(k,0)>=minimum and v[k]>=threshold:
            traits.append((dominant(k,threshold),label))
    for label,k,t in [('Attacks Off Catch','catchDrive',1.65),('Passes Off Drives','drivePass',1.55),
        ('Drives Frequently','drive',6),('Attacks in Isolation','iso',1.3),('Active Cutter','cut',2),
        ('Crashes Offensive Glass','oreb',2.95),('Putback Attempts','crash',1.65),
        ('Uses Off-Ball Screens','offScreen',1.3),('Handoff Receiver','handoff',1.25),
        ('Stationary Threes','stationary3',2.4),('Movement Threes','movement3',2.8),
        ('Off-Dribble Threes','dribble3',1.6),('High-Volume Threes','three',7.6),
        ('Runs in Transition','transition',3.7),('Posts Up','post',2.6),('Passes From Post','postPass',.95),
        ('Rolls After Screens','roll',6),('Pops After Screens','pop',2)]:
        tag(label,k,t)
    if raw.get('handler',0)>=25:
        for k,label,t,f in [('pnrRim','P&R Rim Attacks',1,.14),('pnrMid','P&R Midrange',1.4,.19),
                            ('pnrThree','P&R Threes',1,.14),('handlerPass','P&R Distributor',3,.49)]:
            tag(label,k,t,6,v[k]>=f*v['handler'])
    enrich(position,raw,v,g or {},labels,traits)
    shot_traits(raw,traits)
    (position,name),record=choose(position,labels,m,previous)
    if state is not None:state.update(record)
    duplicates={'Movement Shooter':'Movement Threes','Rolling Big':'Rolls After Screens',
                'Pick-and-Pop Big':'Pops After Screens','Post Scorer':'Posts Up',
                'Spot-Up Shooter':'Stationary Threes'}
    skip={duplicates.get(name),name}
    if name and name.startswith('Isolation'):skip.add('Attacks in Isolation')
    if name and name.startswith('Driving'):skip.add('Drives Frequently')
    if name and name.startswith('Rebounding'):skip.add('Crashes Offensive Glass')
    return dict(position=position,archetype=name,traits=[t for _,t in sorted(traits,reverse=True) if t not in skip][:6])

def evaluate(d,day,grades,battle,previous=None,state=None):
    old,new,_=load_inputs(d)
    roster=json.loads((d/'roster.json').read_text())
    rows={str(r[0])+':'+str(r[2]):r for r in roster['players']}
    if grades['through']!=day or grades['season']!=2027 or grades['grades'].keys()!=rows.keys():
        raise ValueError('Unmatched grade snapshot')
    if battle['through']!=day or battle['season']!=2027 or battle['possessionBattle'].keys()!=rows.keys():
        raise ValueError('Unmatched possession snapshot')
    skills={k:dict(v,battle=battle['possessionBattle'][k]) for k,v in grades['grades'].items()}
    with (d/'history.csv').open() as source:
        hist=history(source)
    def build(x,skills=None):
        return {k:profile(rows[k],r.dropna().to_dict(),hist.get(k.split(":")[0]),skills[k] if skills else {}) for k,r in x.iterrows()}
    prior,out=build(old),build(new)
    records=validate(previous,day)
    events=json.loads((d/'events.json').read_text())
    full={}
    for k,r in new.iterrows():
        record={}
        full[k]=profile(rows[k],{**r.dropna().to_dict(),**events.get(k,{})},hist.get(k.split(':')[0]),skills[k],records.get(k),record)
        if state is not None:state[k]=record
    comparisons=[k for k in out if old.at[k,'min']>=150 and prior[k]['archetype']]
    for field in ('position','archetype'):
        print(field,Counter(p[field] for p in out.values()))
        print('retained',sum(prior[k][field]==out[k][field] for k in comparisons),len(comparisons))
    out=full
    print('full',Counter(p['archetype'] for p in out.values()))
    print('traits',Counter(len(p['traits']) for p in out.values()))
    print('eligible',sum(new['min']>=80),'unassigned',sum(new.at[k,'min']>=80 and not p['archetype'] for k,p in out.items()))
    for k,p in out.items():
        assert len(set(p['traits']))==len(p['traits'])<=6
        assert not p['archetype'] or 2<=len(p['archetype'].split())<=3
        if new.at[k,'min']<80:assert not p['traits']

    return out

def run(repo,syn,espn,synergy,rosterpin,gradefile,battlefile,output,previous=None):
    sp=git(syn,'rev-parse',synergy)
    rev,day=select(repo,syn,espn,sp)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        file=d/'roster.json'
        file.write_text(json.dumps(read(repo,rosterpin,ROSTER)))
        subprocess.run(['node','archetype_inputs.cjs',repo,syn,d,file,rev,sp,day],check=True)
        (d/'history.csv').write_text(git(repo,'show',rev+':data/current_player_season_stats.csv'))
        extract(repo,rev,d)
        state={}
        old=json.loads(Path(previous).read_text()) if previous else None
        players=evaluate(d,day,json.loads(Path(gradefile).read_text()),json.loads(Path(battlefile).read_text()),old,state)
        with open(str(output)+'.private','x') as f:
            json.dump(dict(version=42,season=2027,through=day,state=state),f)
        with open(output,'x') as f:
            json.dump(dict(version=4,season=2027,through=day,count=len(players),players=players),f)

if __name__=='__main__':
    import os
    os.umask(0o077)
    run(*sys.argv[1:])
