"""Independent enumeration of five-player units versus the browser's flow solver."""
import random,json,math,subprocess,itertools
from pathlib import Path
from scipy.optimize import linprog
random.seed(38)
cases=[]
for i in range(100):
 n=random.randint(5,10)
 minutes=[0]*n
 for _ in range(40):
  for j in random.sample(range(n),5):minutes[j]+=1
 rows=[dict(min=m,skills=[s for s in 'abc' if random.random()<.5]) for m in minutes]
 jobs=random.choices('abc',k=random.randint(1,4))
 units=list(itertools.combinations(range(n),5))
 def satisfies(u):
  return any(all(job in rows[j]['skills'] for job,j in zip(jobs,perm)) for perm in itertools.permutations(u,len(jobs)))
 opt=linprog([-int(satisfies(u)) for u in units],A_eq=[[int(i in u) for u in units] for i in range(n)],b_eq=minutes,method='highs')
 assert opt.success
 cases.append([rows,jobs,math.floor(-opt.fun+1e-6)])
for skills,jobs,want in [('ab,a,,,','ab',40),('ab,,,,','ab',0),('ab,b,b,b,','abbb',40)]:
 cases.append([[dict(min=40,skills=list(s)) for s in skills.split(',')],list(jobs),want])
cases.append([[dict(min=20,skills=['a'])],['a'],None])
script=Path(__file__).with_name('overlap.js').read_text()+"""
for(const [rows,jobs,want] of JSON.parse(require('fs').readFileSync(0))) {
 require('node:assert/strict').equal(overlap(rows,jobs),want);
 require('node:assert/strict').equal(overlap(rows.reverse(),jobs.reverse()),want);
}
"""
subprocess.run(['node','-e',script],input=json.dumps(cases),text=True,check=True)
print(len(cases),'cases passed in both orders')
