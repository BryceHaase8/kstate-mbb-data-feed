"""Rebuild previous evidence privately from public snapshot pins."""
import json,sys,os,re,subprocess
from pathlib import Path
from datetime import datetime,date,timedelta
from zoneinfo import ZoneInfo
from daily_publish import git,select
from profile_v4 import run

def load(path):
    return json.loads(path.read_text())

def check(batch,base):
    if set(batch)!={'version','season','through','count','players'} or batch['version']!=4 or batch['season']!=base['season'] or base['season']!=2027:
        raise ValueError('Invalid profile envelope')
    p=batch['players']
    if not (batch['through']==base['through'] and batch['count']==base['count']==len(p)>=5500 and p.keys()==base['grades'].keys()):
        raise ValueError('Mismatched snapshot')
    date.fromisoformat(batch['through'])
    for key,row in p.items():
        if not re.fullmatch('[0-9]+:[0-9]+',key) or set(row)!={'position','archetype','traits'} or row['position'] not in ('Guard','Wing','Forward','Big'):
            raise ValueError('Invalid player record')
        a,t=row['archetype'],row['traits']
        if not isinstance(t,list) or len(t)>6 or len(set(t))!=len(t) or a in t:
            raise ValueError('Invalid traits')
        if a is not None and len(a.split()) not in (2,3):raise ValueError('Invalid role')
        if not all(re.fullmatch('[A-Za-z0-9& -]{2,45}',s) for s in t+([a] if a else [])):
            raise ValueError('Invalid display text')
    if min(sum(bool(r[f]) for r in p.values()) for f in ['archetype','traits'])<2500:
        raise ValueError('Unexpected coverage loss')

def restore(raw,public):
    if raw['through']!=public['through'] or raw['state'].keys()!=public['players'].keys():
        raise ValueError('Cannot recover previous roles')
    for k,s in raw['state'].items():
        r=public['players'][k]
        candidate=[s['position'],s['role']]
        before=[r['position'],r['archetype']]
        s.update(position=before[0],role=before[1],pending=candidate if before!=candidate else None)
    return raw

def snapshot(syn,day):
    for line in git(syn,'log','-100','--format=%H %cI %s').splitlines():
        pin,stamp,subject=line.split(' ',2)
        local=datetime.fromisoformat(stamp).astimezone(ZoneInfo('America/Chicago'))
        if local.date()==date.fromisoformat(day)+timedelta(days=1) and 'refresh synergy pregame exports' in subject.lower():
            return pin
    raise ValueError('Missing Synergy snapshot')

def calculate(repo,syn,feed,roster,d):
    base=load(feed/'grades.json')
    old=feed/'profiles.json'
    day=base['through']
    if load(feed/'possession.json')['through']!=day:raise ValueError('Waiting for possession')
    previous=None
    if old.exists():
        public=load(old)
        if public['through']==day:
            check(public,base)
            print('Already current',day)
            return
        if public['through']>day:raise ValueError('Rollback')
        commit=git(feed,'log','-1','--format=%H','--','profiles.json')
        pins=git(feed,'show','-s','--format=%s',commit).split()
        if pins[:1]!=['Profiles-v42'] or len(pins)!=4 or not all(re.fullmatch('[a-f0-9]{40}',p) for p in pins[1:]):
            raise ValueError('Missing source pins')
        ep,sp,rp=pins[1:]
        for root,pin in [(repo,ep),(repo,rp),(syn,sp)]:
            subprocess.run(['git','-C',root,'fetch','-q','--depth=1','origin',pin],check=True)
        for name in ['grades.json','possession.json']:
            (d/name).write_text(git(feed,'show',commit+':'+name))
        check(public,load(d/'grades.json'))
        run(repo,syn,ep,sp,rp,d/'grades.json',d/'possession.json',d/'raw')
        previous=d/'state'
        previous.write_text(json.dumps(restore(load(d/'raw.private'),public)))
    sp=snapshot(syn,day)
    ep,_=select(repo,syn,'HEAD',sp)
    out=d/'profiles.json'
    run(repo,syn,ep,sp,roster,feed/'grades.json',feed/'possession.json',out,previous)
    check(load(out),base)
    (d/'pins').write_text('Profiles-v42 '+ep+' '+sp+' '+roster)
    print(day,'validated')

if __name__=='__main__':
    os.umask(0o077)
    repo,syn,feed,roster,d=sys.argv[1:]
    calculate(Path(repo).resolve(),Path(syn).resolve(),Path(feed).resolve(),roster,Path(d).resolve())
