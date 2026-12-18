"""Replay private daily caches. Two matched days plus a longer behavior-only test."""
import json,sys
from collections import Counter
from pathlib import Path
from profile_v4 import profile,history,validate

def get(path):
    return json.loads(path.read_text())

def replay(root,days,full):
    roster=get(root/'a17/roster.json')
    rows={i+':'+t:r for r in roster['players'] for i,_,t,*_ in [r]}
    with (root/'a17/history.csv').open() as f:hist=history(f)
    records={}
    last={}
    for day in days:
        d=root/('a'+str(max(12,day)))
        x=get(d/('roles10.json' if day==10 else 'roles12.json'))
        assert x.keys()==rows.keys()
        skills={}
        if full:
            for k,z in get(d/'events.json').items():
                if k in x:x[k].update(z)
            g,b=get(d/'grades.json'),get(d/'possession.json')
            assert g['through']==b['through']=='2026-12-'+str(day)
            assert g['grades'].keys()==b['possessionBattle'].keys()==rows.keys()
            skills={k:dict(v,battle=b['possessionBattle'][k]) for k,v in g['grades'].items()}
        out={}
        current={}
        sample=Counter()
        for k,r in x.items():
            args=rows[k],r,hist.get(k.split(':')[0]),skills.get(k,{})
            raw=profile(*args)
            old=records.get(k)
            current[k]={}
            p=out[k]=profile(*args,old,current[k])
            assert len(set(p['traits']))==len(p['traits'])<=6
            assert p['archetype'] not in p['traits']
            if old and old['minutes']>=80 and old['role'] and r['min']>old['minutes']:
                sample['played']+=1
                sample['raw changes']+=raw['archetype']!=last[k]['archetype']
                sample['stable changes']+=p['archetype']!=old['role']
                sample['confirmed']+=bool(old['pending'] and p['archetype']!=old['role'])
            if old and old['minutes']<80<=r['min']:assert p==raw
            last[k]=raw
        records=current
        print(day,sample,'pending',sum(bool(v['pending']) for v in records.values()))
    if full:
        assert all(last[k]['archetype']==v['archetype'] for k,v in get(root/'v41/scores').items())
        totals=Counter(t for p in out.values() for t in p['traits'])
        print('traits',len(totals),{t:totals[t] for t in ['Lob Threat','Floater Game','Above-Rim Finisher','Corner Shooter','Above-Break Threes','Midrange Scorer','Deep Range','Contested Three Maker','Transition Finisher']})
        print('roles',len(set(p['archetype'] for p in out.values()))-1,sum(bool(p['archetype']) for p in out.values()))
        return out

if __name__=='__main__':
    root=Path(sys.argv[1])
    replay(root,[10,12,16,17],False)
    replay(root,[16,17],True)
