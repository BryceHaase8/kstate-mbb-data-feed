"""Extract local research samples from the pinned ESPN publisher with a read-only event callback."""
from collections import defaultdict,Counter
import json,sys
from pathlib import Path
import pandas as pd

def extract(root, zones=False):
    extra = ['rimA','rimM','fga','fta','oreb','paintA','midA','threeA'] if zones else []
    sys.path.insert(0,str(root/'scripts'))
    import publish_2027_advanced as p
    data=root/'data'
    boxes=p.load_box(data/'advanced_2027_player_box.csv.gz')
    roster={str(a[0]):a for a in json.loads((data/'roster_2027_advanced.json').read_text())['players']}
    rows=[]
    audit=Counter()
    for path in sorted((data/'advanced_2027_pbp/games').glob('*.csv.gz')):
        gid=path.name[:-7]
        if gid not in boxes:continue
        box=boxes[gid]
        events=p.read_csv(path)
        shots,reason=p.shot_game(gid,events,box)
        if reason:
            audit[reason]+=1
            continue
        counts=defaultdict(Counter)
        def observe(team,active,stats):
            other=next(t for t in active if t!=team)
            key=team,tuple(sorted(active[team])),tuple(sorted(active[other]))
            counts[key].update(stats)
        valid,reason=p.lineup_game(gid,events,box,shots,roster,observe)
        if not valid:
            audit[reason]+=1
            continue
        audit['verified']+=1
        for (t,o,d),s in counts.items():
            assert len(set(o+d))==10
            poss=s['fga']+.44*s['fta']+s['tov']-s['oreb']
            rows.append((gid,t,o,d,poss,s['pts'],s['fga']+.44*s['fta']+s['tov'],*(s[k] for k in extra)))
    print(audit)
    return pd.DataFrame(rows,columns=['gameId','teamId','o','d','poss','pts','chances']+extra)

if __name__=='__main__':
    extract(Path(sys.argv[1]), '--zones' in sys.argv).to_json(sys.argv[2],orient='records',lines=True)
