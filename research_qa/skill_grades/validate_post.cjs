// Redirect to private scratch. Enforce the original action-level correction filters.
const M=require('./interior_v01.cjs'),S=require('./screening_v01.cjs');
const [root,syn,cache]=process.argv.slice(2);
const a=cache?require('v8').deserialize(require('fs').readFileSync(cache)):M.load(root,syn);
const rows=new Map(M.score(a,M.fit(a),S.end).map(r=>[r.key,r]));
const out={};
for(const r of M.future(M.sample(a,S.end),M.latest.through)){
 const key=r.p.key,b=r.p.reports[M.latest.through].drive;
 const x=S.points(r.c.drive),y=S.points(b);
 const points=x!==null&&y!==null&&y>=x&&y-x<=4*r.w?y-x:null;
 out[key]=[r.w,r.target,rows.get(key).forecast,points];
}
process.stdout.write(JSON.stringify(out));
