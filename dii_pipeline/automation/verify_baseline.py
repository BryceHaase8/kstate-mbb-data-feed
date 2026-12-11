import csv,json,hashlib
from pathlib import Path
root=Path('data/development/current')
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
teams=read(root/'d2_teams.csv');players=read(root/'d2_player_season_stats.csv');audit=read(root/'d2_data_quality.csv')
ids={t['team_id'] for t in teams}
assert len(teams)==len(ids)==298
assert len(audit)==298 and {a['team_id'] for a in audit}==ids
assert len(players)>=4500 and len({p['player_key'] for p in players})==len(players)
assert all(p['season']=='2026-27' and p['team_id'] in ids for p in players)
s=json.loads((root/'summary.json').read_text())
assert s['validated']>=275 and s['reported_players']>=3988
assert sum(a['stats_status']=='validated' for a in audit)==s['validated']
assert sum(p['stats_status']=='reported' for p in players)==s['reported_players']
print(json.dumps({'directory':len(teams),'validated':s['validated'],'reported':s['reported_players'],'players':len(players)}))
