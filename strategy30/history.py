import csv,statistics as s,sys,json,collections
rows=collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1])):
 y=int(r['season'])
 if 2023<=y<=2026 and r['athlete_id']:rows[y,r['athlete_id']].append(r)
groups=collections.defaultdict(list)
n=0
for (y,i),a in rows.items():
 if y==2026 or len(a)!=1 or float(a[0]['minutes'] or 0)<300:continue
 n+=1
 b=rows.get((y+1,i),[])
 if len(b)!=1:continue
 a,b=a[0],b[0]
 if not a['team_id'] or not b['team_id'] or not a['mpg'] or not b['mpg']:continue
 groups['same' if a['team_id']==b['team_id'] else 'changed'].append((float(a['mpg']),float(b['mpg'])))
def stats(v):
 d=[b-a for a,b in v]
 return dict(n=len(d),meanDelta=s.mean(d),sdDelta=s.stdev(d),medianAbs=s.median(map(abs,d)))
out={'prior':n,'unmatched':n-sum(map(len,groups.values()))}
for k,v in groups.items():out[k]=[stats(v),stats([(a,b) for a,b in v if 15<=a<25]),stats([(a,b) for a,b in v if a>=30])]
print(json.dumps(out,indent=2))
