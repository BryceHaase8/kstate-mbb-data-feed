"""Research only. stdout is aggregate. All dates use the 2026 calendar."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import rankdata

SKILLS = 'shooting threat finishing touch making pressure creation playmaking selection decision security offball screening post perimeter interior rim disruption oreb dreb'.split()


def staff(inputs, events):
    assert len(inputs)==5587 and inputs.keys()==events.keys()
    out = {}
    for key,p in inputs.items():
        values = p['grades']+[r[0] for r in events[key]]
        assert len(values)==20 and all(type(x) is int and 0<=x<=100 for x in values)
        out[key]=dict(zip(SKILLS,values))
    return out


def logs(root, keys, future, cutoff="2026-12-11", end="2026-12-12"):
    shots = defaultdict(list)
    for f in (root/'public/portal_shots_2027').glob('shots_*.json'):
        for i,rows in json.loads(f.read_text())['players'].items():
            for r in rows:
                shots[i,r[0],str(r[1])].append(r)
    for f in (root/'public/portal_game_logs_2027').glob('games_*.json'):
        for i,rows in json.loads(f.read_text())['players'].items():
            if i not in keys:
                continue
            for r in rows:
                if (r[2]>cutoff) != future or r[2]>end:
                    continue

                idx,t,team = keys[i]
                if team!=r[3]:
                    continue
                s=shots[i,r[1],t]
                ok=len(s)==r[18] and sum(x[4] for x in s)==r[17] and sum(x[3]==3 for x in s)==r[20]
                yield idx,2 if future else int(r[2]>'2026-11-25'),r,s if ok else None


def box(old,new,roster,cutoff='2026-12-11',end='2026-12-12'):
    keys={k.split(':')[0]:(i,k.split(':')[1],team) for i,(k,team) in enumerate(roster.items())}
    assert len(keys)==len(roster)
    rows=list(logs(old,keys,False,cutoff,end))
    if new is not None: rows.extend(logs(new,keys,True,cutoff,end))
    zone=defaultdict(lambda:np.zeros(2))
    for _,d,_,s in rows:
        if d==0 and s:
            for x in s:
                zone[x[-1]] += [x[3]*x[4],1]
    value={z:y/n for z,(y,n) in zone.items()}
    a=np.zeros((len(keys),3,20,2))
    seen=set()
    for i,d,r,s in rows:
        assert (i,r[1]) not in seen
        seen.add((i,r[1]))
        m,ast,to,fga,threes,att,fta=[r[j] for j in (9,12,15,18,19,20,22)]
        if not m:
            continue
        b=a[i,d]
        b[0]+=[threes,att]
        b[1]+=[threes,m]
        b[7]+=[ast,m]
        b[10]+=[-to,fga+.44*fta+ast+to]
        if s is None:
            continue
        b[5,1]+=m
        b[6,1]+=m
        b[11,1]+=m
        for x in s:
            z=x[-1]
            if z=='Rim':
                b[2]+=[x[4],1]
                b[5,0]+=1
            if z in ('Short Paint','Midrange'):
                b[3]+=[x[4],1]
            b[4]+=[x[3]*x[4]-value[z],1]
            b[8]+=[value[z],1]
            b[11 if x[7] else 6,0]+=x[4]
    return a


def increment(left,right,cap):
    if not left or not right:
        return [0,0]
    y,n=np.subtract(right,left)
    return [y,n] if n>0 and 0<=y<=cap*n else [0,0]


def panel(folder,old,new):
    inputs=json.loads((folder/'inputs.json').read_text())
    destination=json.loads((folder/"destination.json").read_text())
    events=json.loads((folder/'events.json').read_text())
    grades=staff(inputs,events)
    roster=json.loads((old/'data/roster_2027_advanced.json').read_text())
    pos={str(i)+':'+str(t):p[-1:] or '?' for i,_,t,p,*rest in roster['players']}
    teams={k:roster['teams'][k.split(':')[1]] for k in grades}
    a=box(old,new,teams)
    hist=defaultdict(set)
    past=defaultdict(lambda:np.zeros((20,2)))
    with open(folder/'history.csv') as f:
        for r in csv.DictReader(f):
            if r['season']=='2026' and float(r['minutes'])>0:
                hist[r['athlete_id']].add(r['team_id'])
                m,t,n,ast,to,fga,fta=[float(r[v]) for v in ('minutes','three_pm','three_pa','ast','tov','fga','fta')]
                past[r['athlete_id']][[0,1,7,10]] += [[t,n],[t,m],[ast,m],[-to,fga+.44*fta+ast+to]]
    group=[]
    for i,k in enumerate(grades):
        athlete,t=k.split(':')
        a[i,:,9]=destination[k][:3]
        inputs[k]["decision"]=destination[k][3]
        h=hist[athlete]
        group.append('same' if t in h else 'transfer' if h else 'unlinked')
        for j,v in enumerate(inputs[k]['series']):
            # First available baseline by Dec 9. No zero imputation for absent reports.
            start=next((r for r in v[:3] if r),None)
            cap=4 if j<2 else 1
            a[i,0,j+12]=start or [0,0]
            a[i,1,j+12]=increment(start,v[3],cap)
            a[i,2,j+12]=increment(v[3],v[4],cap)
            if v[3] is None:
                a[i,2,j+12]=0
        for j,r in enumerate(events[k]):
            a[i,:,j+16]=r[1:]
    return a,np.array([list(p.values()) for p in grades.values()]),np.array(group),np.array([pos[k] for k in grades]),inputs,np.array([past[k.split(':')[0]] for k in grades])


def prior(x,role,strength):
    y,n=x.T
    mu=y.sum()/n.sum()
    # DI -> listed position -> player. Same outcome units across positions.
    if np.isinf(strength):
        return np.full(len(n),mu)
    _,ids=np.unique(role,return_inverse=True)
    return ((np.bincount(ids,y)+mu*strength)/(np.bincount(ids,n)+strength))[ids]


def update(x,base,k):
    y,n=x.T
    return base if np.isinf(k) else (y+k*base)/(n+k)


def loss(x,p):
    y,n=x.T
    ok=n>0
    return np.average((y[ok]/n[ok]-p[ok])**2,weights=n[ok])


def tune(x,z,role):
    # Estimate both pooling strengths by pre-cutoff predictive risk.
    unit=np.median(x[x[:,1]>0,1])
    best=None
    for h in unit*np.array([1,10,100,1000,np.inf]):
        base=prior(x,role,h)
        for k in unit*np.array([.03,.1,.3,1,3,10,30,np.inf]):
            trial=loss(z,update(x,base,k)),h,k
            if best is None or trial<best:
                best=trial
    return best[1:]


def correlation(x,p):
    y,n=x.T
    ok=n>0
    u,v=rankdata(y[ok]/n[ok]),rankdata(p[ok])
    return np.corrcoef(u,v)[0,1] if u.std() and v.std() else np.nan


def run(folder,old,new):
    a,g,group,role,inputs,past=panel(folder,old,new)
    minutes=a[:,:2,1,1].sum(1)
    print('Roster',len(g),'cells',g.size,'zero minutes',sum(minutes==0))
    print('Cohorts',[(s,int(sum(group==s))) for s in np.unique(group)])
    results=defaultdict(list)
    for j,name in enumerate(SKILLS):
        x,z,test=a[:,:,j].transpose(1,0,2)
        h,k=tune(x,z,role)
        train=x+z
        if j==9:
            train=np.array([p["decision"] for p in inputs.values()],float)
        if 12<=j<16:
            train=np.array([p['series'][j-12][3] or [0,0] for p in inputs.values()],float)
        base=prior(train,role,h)
        pred=update(train,base,k)
        assert np.isfinite(pred).all() and np.allclose(pred[train[:,1]==0],base[train[:,1]==0])
        if past[:,j,1].sum():
            # Discount prior-season counts. Choose discount without the final window.
            history=past[:,j]
            initial=prior(x,role,h)
            discount=min([0,.1,.25,.5,1],key=lambda d:loss(z,update(x+d*history,initial,k)))
            alt=update(train+discount*history,base,k)
            print('history',name,*(round(100*(1-loss(test[b],alt[b])/loss(test[b],pred[b])),2)
                  for b in [group!='',group=='same',group=='transfer']))
        raw=np.divide(*train.T,out=base.copy(),where=train[:,1]>0)
        n=train[:,1]
        sparse=(n>0)&(n<=np.quantile(n[n>0],.25))
        valid=test[:,1]>0
        print(name,sum(valid),sum(valid&sparse),*(round(correlation(test,v),3) for v in [g[:,j],pred]),
              round(100*(1-loss(test,pred)/loss(test,raw)),2))
        after=update(train+test,base,k)
        assert np.isfinite(after).all()
        if loss(test,pred)>=loss(test,base): print("prior at least as good",name)
        assert np.array_equal(after[~valid],pred[~valid])
        results['prior'].append((100*(1-loss(test,pred)/loss(test,base)),np.nan))
        for label,mask in [('all',n>=0),('sparse',sparse),('low',(minutes>0)&(minutes<60)),
                           ('none',n==0)]+[(s,group==s) for s in np.unique(group)]:
            mask=mask&valid
            if mask.sum()>=30 and loss(test[mask],raw[mask])>0:
                results[label].append((100*(1-loss(test[mask],pred[mask])/loss(test[mask],raw[mask])),
                                       correlation(test[mask],pred[mask])-correlation(test[mask],g[mask,j])))
    for label,r in results.items():
        delta,rho=np.array(r).T
        print(label,len(r),sum(delta>0),round(np.median(delta),2),sum(rho>0),sum(np.isfinite(rho)))
    for j in range(2):
        states=np.array([p['usage'][j] for p in inputs.values()])
        for state in np.unique(states):
            mask=(states==state)&(minutes>=200)
            print(j,state,sum(mask),np.median(g[mask,12+j]) if mask.any() else '-')


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
