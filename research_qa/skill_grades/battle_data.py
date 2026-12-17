"""Aggregate verified shot events and seconds by ten-player combination. Private scratch only."""
import json,sys,importlib.util,csv
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np

def metrics(t):
    points,fga,fta,orb,to=t.T
    a=fga+.44*fta
    pace=(a-orb+to).mean()
    assert min(a)>0 and pace>0
    ts=points/(2*a)
    eff=ts[0]-ts[1]
    extra=a[0]-a[1]
    assert abs(eff*a.sum()+extra*ts.sum()-points[0]+points[1])<1e-7
    return a,pace,np.array([100*eff,100*extra/pace])

def replay(pub,ev,box,L,teams,index,tot):
    active={t:{i for i,v in box.items() if v['team']==t and v['started']} for t in teams}
    prev=0
    groups=defaultdict(lambda:np.zeros(7))
    def lineup():
        if any(len(g)!=5 for g in active.values()):raise ValueError('substitution')
        return tuple(index[i+':'+t] for t in teams for i in sorted(active[t]))
    for e in sorted(ev,key=lambda e:sum(pub.elapsed(e))):
        now=sum(pub.elapsed(e))
        if now>prev:groups[lineup()][0]+=now-prev
        prev=now
        team=e['team_id']
        kind=pub.kind(e)
        if kind=='sub':
            i,j=e['athlete_id_1'],e['athlete_id_2']
            s=active[team]
            if j in box and box[j]['team']==team and (i in s)!=(j in s):s.symmetric_difference_update([i,j])
            elif 'subbing in' in e['text'].lower():s.add(i)
            elif 'subbing out' in e['text'].lower():s.remove(i)
            else:raise ValueError('substitution')
        elif kind in ('shot','ft'):
            a=pub.event_stats(e)
            j=1+3*teams.index(team)
            groups[lineup()][j:j+3]+=[a.get('pts',0),a.get('fga',0),a.get('fta',0)]
    length=2400+300*(max(int(e['period_number']) for e in ev)-2)
    if length>prev:groups[lineup()][0]+=length-prev
    ids=np.array(list(groups))
    s=np.array(list(groups.values()))
    if not np.array_equal(s[:,1:].sum(0),tot[:,:3].ravel()):raise ValueError('score')
    assert s[:,0].sum()==length
    for i,v in L.items():
        t=v['teamId']
        k=index.get(i+':'+str(t))
        if k is None and not v['boxMinutes']:continue
        if k is None:raise ValueError('identity')
        actual=s[(ids==k).any(1)].sum(0)
        if abs(actual[0]/60-v['boxMinutes'])>max(1.75,.05*v['boxMinutes']):raise ValueError('minutes')
        side=['off','def'] if str(t)==teams[0] else ['def','off']
        if list(actual[1:])!=[v['stats']['on'][z][f] for z in side for f in ('pts','fga','fta')]:raise ValueError('player')
    a,pace,y=metrics(tot)
    x=s[:,1:].reshape(-1,2,3)
    attempts=x[:,:,1]+.44*x[:,:,2]
    # Subtract a common 55% TS reference to center unequal shot counts.
    # Within each game the reference terms cancel exactly.
    z=(x[:,:,0]/2-.55*attempts)/a
    contribution=np.c_[100*(z[:,0]-z[:,1]),100*(attempts[:,0]-attempts[:,1])/pace]
    assert np.allclose(contribution.sum(0),y)
    return ids,s[:,0]/length,contribution,y,pace,attempts

def load(root):
    spec=importlib.util.spec_from_file_location('publisher',root/'scripts/publish_2027_advanced.py')
    pub=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pub)
    data=root/'data'
    roster=json.loads((data/'roster_2027_advanced.json').read_text())
    teams=roster['teams']
    keys=[str(i)+':'+str(t) for i,_,t,*_ in roster['players']]
    ids={k:i for i,k in enumerate(keys)}
    assert len(ids)==len(keys)
    names={v:k for k,v in teams.items()}
    games=defaultdict(dict)
    logs=[]
    fields=[9,10,18,22,23,24,15,12,13,14,16]
    for f in sorted((root/'public/portal_game_logs_2027').glob('games_*.json')):
        for i,rows in json.loads(f.read_text())['players'].items():
            for r in rows:
                t=names.get(r[3])
                if not t:continue
                day=int(r[2].replace('-',''))
                g=games[str(r[1])]
                rec=g.setdefault(t,[day,r[5],r[6],np.zeros(5)])
                rec[3]+=np.array([r[j] for j in [10,18,22,23,15]])
                key=i+':'+t
                if key in ids and r[9]>0:logs.append([day,ids[key],*[r[j] for j in fields]])
    boxes=pub.load_box(data/'advanced_2027_player_box.csv.gz')
    qa=Counter()
    result=[]
    for f in sorted((data/'advanced_2027_verified_games').glob('*.json')):
        obj=json.loads(f.read_text())
        if not obj['qa'].get('lineupVerified'):continue
        g=games[f.stem]
        if len(g)!=2 or any(v[2]!=v[3][0] for v in g.values()):
            qa['box']+=1
            continue
        sides=sorted(g)
        home=lambda t:{'home':1,'away':-1}.get(g[t][1],0)
        tot=np.array([g[t][3] for t in sides])
        ev=pub.read_csv(data/'advanced_2027_pbp/games'/(f.stem+'.csv.gz'))
        try:
            rows=replay(pub,ev,boxes[f.stem],obj['lineup'],sides,ids,tot)
        except (ValueError,KeyError) as e:
            qa[str(e) if isinstance(e,ValueError) else 'identity']+=1
            continue
        result.append((g[sides[0]][0],f.stem,sides,(home(sides[0])-home(sides[1]))/2,tot,*rows))
        qa['accepted']+=1
    print(qa,len(logs),len(keys))
    return keys,np.array(logs),sorted(result)
if __name__=='__main__':
    import pickle
    with open(sys.argv[2],'xb') as f:pickle.dump(load(Path(sys.argv[1])),f)
