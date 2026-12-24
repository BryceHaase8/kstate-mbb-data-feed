"""Compact, current-only national leaderboard with tied ranks and midpoint percentiles."""
import json, math, re, sys
from datetime import date
from pathlib import Path


def leaderboard(players):
    n = len(players)
    if not n or any(not re.fullmatch(r'[0-9]+:[0-9]+',i) for i in players):
        raise ValueError('Invalid identities')
    if len({i.split(':')[0] for i in players})!=n:
        raise ValueError('Repeated athlete')
    result = {}
    for key,row in players.items():
        if (len(row)!=3 or not all(type(x) in (int,float) and math.isfinite(x) for x in row)
                or abs(row[0]+row[1]-row[2])>.001):
            raise ValueError('Invalid component')
        result[key] = list(row)+[None]*6
    for col in range(3):
        keys = sorted(players,key=lambda i:-players[i][col])
        start = 0
        while start<n:
            end = start+1
            while end<n and players[keys[start]][col]==players[keys[end]][col]:
                end += 1
            pct = round(100*(n-(start+end)/2)/n,1)
            for i in keys[start:end]:
                result[i][3+col],result[i][6+col] = start+1,pct
            start = end
    return result


def build(root):
    doc = json.loads((root/'impact-current-rc2.json').read_text())
    meta = json.loads((root/'public/portal_game_logs_2027/manifest.json').read_text())
    info = json.loads((root/'f00.json').read_text())['players']
    expected = {str(i)+':'+str(p['latest']['teamId']) for i,p in info.items()
                if p['latest']['season']==2027 and p['latest']['minutes']>0}
    if (doc['season']!=2027 or doc['through']!=meta['latestGameDate'] or
        doc['model']!='current-v4-rc2' or doc['status']!='research-only' or
        doc['components']!=['offense','defense','total'] or
        len(expected)!=meta['playersWithGames'] or set(doc['players'])!=expected):
        raise ValueError('Source mismatch')
    return dict(schema=1,season=2027,model='current-v4-rc2',through=doc['through'],
                synergySnapshot=doc['synergySnapshot'],count=len(expected),pool='active',
                players=leaderboard(doc['players']))


def validate(doc,previous=None):
    if set(doc)!=set('schema season model through synergySnapshot count pool players'.split()):
        raise ValueError('Unexpected fields')
    lag=(date.fromisoformat(doc['through'])-date.fromisoformat(doc['synergySnapshot'])).days
    if (doc['schema']!=1 or doc['season']!=2027 or doc['model']!='current-v4-rc2'
        or doc['pool']!='active' or not 0<=lag<=3 or doc['count']!=len(doc['players'])
        or doc['count']<5000 or doc['players']!=leaderboard({k:v[:3] for k,v in doc['players'].items()})):
        raise ValueError('Invalid leaderboard')
    if previous and (doc['through']<previous['through'] or doc['count']<.98*previous['count']
                     or doc['synergySnapshot']<previous['synergySnapshot']):
        raise ValueError('Stale or incomplete release')


if __name__=='__main__':
    root=Path(sys.argv[1])
    doc=build(root)
    validate(doc)
    (root/'impact.json').write_text(json.dumps(doc,sort_keys=True,separators=(',',':'),allow_nan=False))
