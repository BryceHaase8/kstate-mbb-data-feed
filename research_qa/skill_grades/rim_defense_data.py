"""Read an archived ESPN publisher checkout. No changes to published data."""
import importlib.util
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np


def replay(pub, events, box, verified, ids, disruption=False, boards=False):
    defensive = boards=='defensive'
    teams = set(r['team'] for r in box.values())
    active = {t: {p for p,r in box.items() if r['team']==t and r['started']} for t in teams}
    if len(teams)!=2 or any(len(s)!=5 for s in active.values()):
        return 'starters'
    frame = pub.coordinate_frame(events)
    if frame is None:
        return 'frame'
    checks = defaultdict(Counter)
    shots = []
    for e in sorted(events, key=lambda e: sum(pub.elapsed(e))):
        k = pub.kind(e)
        t, a, b = e['team_id'], e['athlete_id_1'], e['athlete_id_2']
        if k=='sub':
            if t not in teams or a not in box or box[a]['team']!=t:
                return 'sub'
            s = active[t]
            if b in box and box[b]['team']==t and (a in s)!=(b in s):
                s.symmetric_difference_update([a,b])
            elif b not in box and 'subbing in' in e['text'].lower() and a not in s:
                s.add(a)
            elif b not in box and 'subbing out' in e['text'].lower() and a in s:
                s.remove(a)
            else:
                return 'sub'
        if boards and k in ('oreb','dreb') and t in teams:
            if any(len(s)!=5 for s in active.values()):
                return 'board_lineup'
            other, = teams-{t}
            offense,defense = (t,other) if k=='oreb' else (other,t)
            sides = (defense,offense) if defensive else (offense,defense)
            for pid in active[sides[0]]:
                checks[pid][k]+=1
            # Team rebounds cannot establish an individual winner.
            if not a.isdigit():
                continue
            if a not in active[t]:
                return 'rebounder'
            lineup = [ids.get(pid+':'+side) for side in sides for pid in sorted(active[side])]
            if None in lineup or len(set(lineup))!=10:
                return 'identity'
            shots.append([*lineup,int(k==('dreb' if defensive else 'oreb')),ids[a+':'+t]])
            continue
        if disruption and k=='tov' and t in teams:
            if any(len(s)!=5 for s in active.values()):
                return 'turnover_lineup'
            opp, = teams-{t}
            for pid in active[opp]:
                checks[pid]['tov']+=1
            lineup = [ids.get(pid+':'+side) for side in (opp,t) for pid in sorted(active[side])]
            if None in lineup or len(set(lineup))!=10:
                return 'identity'
            shots.append([*lineup,1,0])
            continue
        if k!='shot':
            continue
        if any(len(s)!=5 for s in active.values()) or a not in active.get(t,set()):
            return 'shooter'
        opp, = teams-{t}
        stats = pub.event_stats(e,frame)
        if not any(stats.get(z+'A') for z in ['rim','paint','mid','corner','above','deep']):
            return 'zone'
        rim, made = stats.get('rimA',0), stats.get('rimM',0)
        for p in active[opp]:
            checks[p].update(fga=1,rimA=rim,rimM=made)
        lineup = [ids.get(p+':'+side) for side in (opp,t) for p in sorted(active[side])]
        if None in lineup or len(set(lineup))!=10:
            return 'identity'
        if not boards:
            shots.append([*lineup,0,0] if disruption else [*lineup,rim,made])
    for p,r in verified.items():
        ref = r['stats']['on']['def']
        if boards and any(checks[p][k]!=r['stats']['on']['def' if defensive else 'off'].get(k,0) for k in ('oreb','dreb')):
            return 'board_totals'
        if disruption and checks[p]['tov']!=ref.get('tov',0):
            return 'turnover_totals'
        if any(checks[p][k]!=ref.get(k,0) for k in ('fga','rimA','rimM')):
            return 'totals'
    return shots


def load(root, disruption=False, boards=False):
    assert not (boards and disruption)
    root = Path(root)
    spec = importlib.util.spec_from_file_location('publisher',root/'scripts/publish_2027_advanced.py')
    pub = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pub)
    data = root/'data'
    roster = json.loads((data/'roster_2027_advanced.json').read_text())
    keys = [str(p[0])+':'+str(p[2]) for p in roster['players']]
    ids = {key:i for i,key in enumerate(keys)}
    names = [(p[1],roster['teams'][str(p[2])]) for p in roster['players']]
    by_team = {(str(p[0]),names[i][1]):i for i,p in enumerate(roster['players'])}
    assert len(ids)==len(keys)==len(by_team)
    assert boards in (False,True,'defensive')
    stat = 24 if boards=='defensive' else 23 if boards else 13 if disruption else 14
    dates, logs, seen = {}, [], set()
    for f in sorted((root/'public/portal_game_logs_2027').glob('games_*.json')):
        s = json.loads(f.read_text())
        assert s['season']==2027 and [s['fields'][j] for j in (9,stat,16)]==['minutes','dreb' if boards=='defensive' else 'oreb' if boards else 'stl' if disruption else 'blk','pf']
        for pid, games in s['players'].items():
            for g in games:
                i = by_team.get((pid,g[3]))
                if i is None or not g[9]:
                    continue
                gid, day = str(g[1]), int(g[2].replace('-',''))
                assert dates.setdefault(gid,day)==day and (gid,i) not in seen
                seen.add((gid,i))
                if all(isinstance(g[j],(int,float)) and g[j]>=0 for j in (9,stat,16)):
                    logs.append([day,i,g[9],g[stat],int(gid) if boards else g[16]])
    boxes = pub.load_box(data/'advanced_2027_player_box.csv.gz')
    shots,qa = [],Counter()
    for f in sorted((data/'advanced_2027_verified_games').glob('*.json')):
        game = json.loads(f.read_text())
        if not game['qa'].get('lineupVerified') or not game['qa'].get('shotsVerified'):
            continue
        gid = f.stem
        if gid not in dates or gid not in boxes:
            qa['unmatched']+=1
            continue
        events = pub.read_csv(data/'advanced_2027_pbp/games'/(gid+'.csv.gz'))
        rows = replay(pub,events,boxes[gid],game['lineup'],ids,disruption,boards)
        if isinstance(rows,str):
            qa[rows]+=1
            continue
        qa['accepted']+=1
        shots.extend([dates[gid],int(gid),*r] for r in rows)
    return keys,names,np.asarray(logs),np.asarray(shots,dtype=np.int64),dict(qa)
