"""Private research output only. One player metric and two team differentials."""
import sys,csv,json
from pathlib import Path
import numpy as np
from scipy.stats import norm
from possession_model import load,team_metrics

def score(b,day,scale):
    if not np.isfinite(scale) or scale<=0:raise ValueError('Missing reference scale')
    if str(day) not in b.ctx:raise ValueError('Missing matching Synergy snapshot')
    if not np.any(b.days==day):raise ValueError('No verified games on requested date')
    p=b.train(day)['stabilized'][0]
    p=np.where((b.minutes==0)&(b.exposure==0),0,p)
    grades=np.rint(100*norm.cdf(p/scale)).astype(int)
    assert len(set(b.keys))==len(grades) and np.isfinite(p).all() and np.all((grades>=0)&(grades<=100))
    assert (grades[(b.minutes==0)&(b.exposure==0)]==50).all()
    return p,grades

def anchor(b):
    p=b.train(20261207)['stabilized'][0]
    return float(p[b.exposure>=2].std())

def release(b,root,out):
    date=json.loads((root/'public/portal_game_logs_2027/manifest.json').read_text())['latestGameDate']
    day=int(date.replace('-',''))
    if day!=b.days.max() or b.logs[:,0].max()!=day:raise ValueError('Mixed dates')
    scale_file=out.parent/'possession_scale.json'
    if not scale_file.exists():
        raise ValueError('Freeze reference with --freeze in private scratch first')
    scale=json.loads(scale_file.read_text())['scale']
    p,g=score(b,day,scale)
    out.mkdir(exist_ok=False)
    with (out/'players.csv').open('x') as f:
        w=csv.writer(f)
        w.writerow(['key','possessionBattle','netTSA100','orb','drb','security','takeaways','otherAdjustment'])
        w.writerows((k,int(a),v,*c,v-c.sum()) for k,a,v,c in zip(b.keys,g,p,b.components))
    with (out/'teams.csv').open('x') as f:
        w=csv.writer(f)
        w.writerow(['team','games','ts','opp_ts','efficiency_pp','tsa_diff','tsa_per_game','tsa100'])
        w.writerows(team_metrics(b.games))
    (out/'possession.json').write_text(json.dumps(dict(season=2027,through=date,count=len(g),
        possessionBattle=dict(zip(b.keys,g.tolist()))),separators=(',',':')))
    print(date,len(g),'with lineups',sum(b.exposure>0),'neutral fallback',sum((b.minutes==0)&(b.exposure==0)))
    for label,m in [('all',np.ones(len(g),bool)),('limited',b.minutes<=50),('regular',b.minutes>=250)]:
        print(label,sum(m),np.percentile(g[m],[0,10,50,90,100]))
if __name__=='__main__':
    root,cache,prior_file,ctx,out=map(Path,sys.argv[1:6])
    b=load(root,cache,prior_file,ctx)
    if '--freeze' in sys.argv:
        with (out.parent/'possession_scale.json').open('x') as f:
            json.dump(dict(scale=anchor(b),reference=20261207),f)
    release(b,root,out)
