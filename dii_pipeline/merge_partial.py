"""Keep last good conference snapshot per team; reject regressing partial rows."""
import argparse,json
from pathlib import Path
from scrape_d2 import norm,write_csv
from recover_presto import read,groups
COUNTS=('gp','minutes','pts','fgm','fga','fg3m','fg3a','ftm','fta','oreb','dreb','reb','ast','stl','blk')
def key(r):return norm(r['name'])
def valid(rows):
    if not rows or len({key(r) for r in rows})!=len(rows):return False
    try:
        return all(all(int(r[k])>=0 for k in COUNTS) and int(r['pts'])==2*int(r['fgm'])+int(r['fg3m'])+int(r['ftm']) and int(r['reb'])==int(r['oreb'])+int(r['dreb']) for r in rows)
    except (KeyError,ValueError,TypeError):return False
def decide(old,new):
    if not valid(new):return 'invalid_or_missing'
    by={key(p):p for p in new}
    for p in old:
        q=by.get(key(p))
        if q is None:return 'player_missing'
        if any(int(q[k])<int(p[k]) for k in COUNTS):return 'count_regression'
    return 'accepted'
def merge(paths,out):
    selected={};audit=[]
    for path in paths:
        if not path.exists():continue
        for tid,rows in groups(read(path)).items():
            decision=decide(selected.get(tid,[]),rows)
            if decision=='accepted':selected[tid]=rows
            audit.append(dict(team_id=tid,source=str(path),decision=decision,records=len(rows)))
    result=[p for tid in sorted(selected) for p in selected[tid]]
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'conference_partial_players.csv',result)
    write_csv(out/'partial_merge_audit.csv',audit)
    print(json.dumps(dict(partial_schools=len(selected),partial_players=len(result),holds=sum(a['decision']!='accepted' for a in audit))))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,action='append',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();merge(a.input,a.out)
