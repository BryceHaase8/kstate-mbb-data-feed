import json,subprocess,datetime as dt,pathlib
for year,day in [(2023,14),(2024,19),(2025,18),(2026,17)]:
 field=set()
 for i in range(4):
  stamp=f'{year}03{day+i:02}'
  file=pathlib.Path('tournaments')/stamp
  if not file.exists():
   file.write_bytes(subprocess.check_output(['curl','--compressed','-fsSL','https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates='+stamp]))
  events=json.loads(file.read_bytes()).get('events',[])
  for e in events:
   c=e['competitions'][0]
   note=' '.join(n['headline'] for n in c.get('notes',[]))
   if 'Basketball Championship' in note and ('First Four' in note or '1st Round' in note):
    field.update(p['team']['displayName'] for p in c['competitors'])
  print(stamp,len(events),len(field))
 assert len(field)==68
 (file.parent/str(year)).write_text(json.dumps(sorted(field)))
