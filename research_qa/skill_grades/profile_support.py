"""Current season scouting evidence and conservative previous-season fallback."""
import csv
from collections import Counter,defaultdict

def history(stream):
    totals=defaultdict(Counter)
    for r in csv.DictReader(stream):
        if r['season']=='2026':
            totals[r['athlete_id']].update({k:float(r[k]) for k in ('minutes','ast','three_pa','fga','oreb')})
    return totals

def fallback(position,h,r):
    if not h or h['minutes']<300:return None
    m=r['min']
    # Prior carries at most 100 minutes. Do not project Synergy actions from box stats.
    w=min(h['minutes']/6,100)
    def rate(k,key):
        return 40*(r.get(k,0)+w*h[key]/h['minutes'])/(w+m)
    a,t,f,o=[rate(*pair) for pair in [('ast','ast'),('three','three_pa'),('fga','fga'),('oreb','oreb')]]
    if position in ('Guard','Wing') and a>=5 and (m<40 or r.get('ast',0)*40>=m*2):
        return 'Playmaking '+position
    if t>=6 and t>=.5*f and (m<40 or r.get('three',0)*40>=m*3):
        return {'Forward':'Stretch Four','Big':'Stretch Big'}.get(position,'Shooting '+position)
    if position in ('Forward','Big','Wing') and o>=4 and (m<40 or r.get('oreb',0)*40>=m*2):
        return 'Rebounding '+position
    return None

def enrich(position,r,v,g,labels,traits):
    def add(name,priority=1.2):
        traits.append((priority,name))
    def good(k,limit=80):return g.get(k,0)>=limit
    m=r['min']
    main=v['handler']>=9 and v['ast']>=3.3 and v['handlerPass']>=3
    if main and position in ('Guard','Wing'):
        for k in ('Movement Shooter','Spot-Up Shooter','Shooting '+position):
            labels.pop(k,None)
        labels['Playmaking '+position]=max(1.18,labels.get('Playmaking '+position,0))
        if v['fga']>=12 and v['dribble']>=6:
            labels['Combo Guard' if position=='Guard' else 'Scoring Wing']=1.38
        if position=='Guard' and v['ast']>=5 and v['fga']<10 and r['ast']>=2.5*r.get('tov',100):
            labels['Floor General']=2.5
    if position=='Guard' and v['dribble3']>=2.3 and v['dribble']>=7 and v['dribble3']>=.4*v['three']:
        labels['Pull-Up Guard']=v['dribble3']/1.95
    if position=='Forward':
        labels.pop('Point Forward',None)
        if v['ast']>=3 and v['handler']>=3.5 and v['handlerPass']>=1.4:
            labels['Point Forward']=min(v['handler']/3,v['ast']/2.6,v['handlerPass']/1.25)
        if not labels and min(v['cut'],v['ast'],v['oreb'])>=1 and v['spot']>=2:
            labels['Utility Forward']=1
    if position=='Big' and v['oreb']>=3 and v['cut']>=1.8 and v['roll']>=4 and v['post']<2:
        labels['Energy Big']=1.35
    if r.get('handler',0)>=30:
        reject=r.get('rejectL',0)+r.get('rejectR',0)
        if 8<=reject<=r['handler'] and reject>=.21*r['handler']:add('Rejects Screens',1.65)
        attempts=sum(r.get(k,0) for k in ('pnrRim','pnrMid','pnrThree'))
        if attempts>=.55*r['handler'] and r.get('handlerPass',1000)<.4*r['handler']:
            add('P&R Shot Seeker',1.25)
    if r.get('drive',0)>=30:
        for k in ('left','right'):
            if r.get(k,0)>=.69*r['drive']:add('Drives '+k.title(),1.7)
    if v['fta']>=5 and r.get('fta',0)>=18:add('Draws Fouls')
    if m>=150:
        if good('battle',90) and (v['oreb']>=3 or v['stl']>=1.8):add('Extra Possession Specialist',1.32)
        if good('pressure') and v['drive']>=5:add('Rim Pressure',1.4)
        if good('creation') and v['handler']>=10 and v['dribble']>=6:add('Primary Creator',1.65)
        elif good('creation',65) and 4<=v['handler']<8 and v['ast']>=3:add('Secondary Creator')
        if v['ast']>=4 and v['fga']<8 and v['handlerPass']>=3:add('Pass-First',1.45)
        if v['fga']>=13 and v['ast']<2 and v['dribble']>=6:add('Score-First',1.45)
        if v['fga']<8 and v['ast']>=3 and v['handler']<4 and v['spot']>=2:add('Low-Usage Connector')
        if v['three']>=5 and v['three']>=.55*v['fga'] and good('threat',75):add('Floor Spacer')

        if v['three']<.7 and r.get('fga',0)>=35:add('Rarely Shoots Threes')
        if v['pf']>=4.5:add('Foul Prone')
        if v['stl']>=2 and r.get('stl',0)>=10:add('High Steal Rate')
        if v['dreb']>=6:
            if v['oreb']>=3:
                traits[:]=[t for t in traits if t[1]!='Crashes Offensive Glass']
                add('Two-Way Rebounder',1.7)
            else:add('Defensive Rebounder')
        if v['handler']>=6 and good('security',85):add('Secure Ball Handler')
        if v['tov']>=3 and g.get('security',100)<=20:add('Turnover Prone')
        if good('rim') and v['blk']>=1.5:add('Rim Protector',1.6)
        if v['big']>=5 and v['postFaced']>=2:add('Defends the Post')
        if v['guard']>=5 and v['drivesFaced']>=4:add('Guards Ball Handlers')
        if min(v['big'],v['guard'],v['wing'])>=2.5:add('Guards Multiple Positions')
        if position=='Big' and good('rim',90) and v['blk']>=2 and v['fga']<10:
            labels['Rim Protector']=1.65
        if position=='Wing' and v['three']>=5 and good('shooting',70) and good('perimeter',70) and v['guard']+v['wing']>=6:
            labels['Three-and-D Wing']=1.55
        if position!='Big' and v['fga']<8 and good('interior' if position=='Forward' else 'perimeter',72 if position=='Forward' else 74):
            if (v['big']>=3 if position=='Forward' else v['guard']+v['wing']>=6):
                labels['Defensive '+position]=1.4

def shot_traits(r,traits):
    """Use verified charts with conservative volume and coverage floors."""
    if not r.get("fga"):return
    def add(name,priority):
        traits.append((priority,name))
    if r.get('floaters',0)>=max(9,.1*r['fga']):add('Floater Game',1.7)
    if r.get('lobs',0)>=4:add('Lob Threat',1.8)
    if r.get('dunks',0)>=max(9,.15*r['fga']):add('Above-Rim Finisher',1.6)
    threes=r.get('located3',0)
    attempts=r.get('located',0)
    if 30<=attempts<=r['fga'] and attempts>=.7*r['fga']:
        if 18<=threes<=r['three'] and threes>=.7*r['three']:
            if r.get('corner',0)>=max(10,.45*threes):add('Corner Shooter',1.65)
            if r.get('above',0)>=max(18,.78*threes):add('Above-Break Threes',1.35)
            if r.get('deep',0)>=max(10,.22*threes) and r.get('deepMade',0)>=.33*r['deep']:
                add('Deep Range',1.8)
        if r.get('mid',0)>=max(18,.22*attempts) and r.get('midMade',0)>=.4*r['mid']:
            add('Midrange Scorer',1.55)
    bins=['tight','gap4','gap6','gap10']
    if (all(b+'3' in r and b+'Made' in r for b in bins)
        and sum(r[b+'3'] for b in bins)==r['three']
        and sum(r[b+'Made'] for b in bins)==r['threeMade']
        and 16<=r['tight3']<r['three'] and r['tightMade']>=.4*r['tight3']):
        add('Contested Three Maker',1.8)
    if r.get('breakShots',0)>=16 and r.get('breakMade',0)>=.65*r['breakShots']:
        traits[:]=[t for t in traits if t[1]!='Runs in Transition']
        add('Transition Finisher',1.55)
