"""Match shot descriptions to verified two-point counts, private scratch only."""
import csv,gzip,json,subprocess
from collections import Counter,defaultdict

def actions(data):
    output=defaultdict(Counter)
    for file in (data/'advanced_2027_verified_games').glob('*.json'):
        pbp=data/'advanced_2027_pbp/games'/(file.stem+'.csv.gz')
        if not pbp.exists():continue
        verified=json.loads(file.read_text())
        if verified['season']!=2027 or str(verified['gameId'])!=file.stem:raise ValueError('Wrong verified game')
        expected=Counter((i,str(t),made) for i,shots in verified.get('shots',{}).items()
                         for _,t,_,value,made,*_ in shots if value==2)
        actual=Counter()
        events=defaultdict(Counter)
        with gzip.open(pbp,'rt') as stream:
            for r in csv.DictReader(stream):
                text=r['text'].lower()
                if ' makes ' not in text and ' misses ' not in text:continue
                if 'free throw' in text or 'three point' in text or 'three pointer' in text or 'three-pointer' in text:continue
                i,t=r['athlete_id_1'],r['team_id']
                made=int(' makes ' in text)
                actual[i,t,made]+=1
                z=events[i,t]
                if 'floating' in text:z['floaters']+=1
                if made and 'alley oop' in text:z['lobs']+=1
                if made and 'dunk' in text:z['dunks']+=1
        for (i,t),z in events.items():
            if all(expected[i,t,m]==actual[i,t,m] for m in (0,1)):
                output[i+':'+t].update(z)
    return output

def extract(repo,rev,d):
    with subprocess.Popen(['git','-C',repo,'archive',rev,'data/advanced_2027_verified_games','data/advanced_2027_pbp'],stdout=subprocess.PIPE) as p:
        subprocess.run(['tar','-x','-C',d],stdin=p.stdout,check=True)
        if p.wait():raise ValueError('Missing game archive')
    (d/'events.json').write_text(json.dumps(actions(d/'data')))
