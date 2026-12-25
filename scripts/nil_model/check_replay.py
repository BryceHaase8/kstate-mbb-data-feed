"""Check every reconstructed quote against appearance dates and dated priors."""
import sys,json,collections
from pathlib import Path
from d1_box_evidence import norm
def load(p):return json.loads(p.read_text())
def check(public,path,previous=None):
    data=load(path)
    s=public/'stock_watch'
    dates=data['dates']
    assert data['version']=='V6-replay-1' and data['season']==2027
    assert dates==load(s/'manifest_2027.json')['dates'] and data['asOf']==dates[-1]
    assert data['opening']['5462456']==400000
    assert set(data['prices'])==set(data['opening'])==set(data['series'])|set(data['held'])
    if previous and previous.exists():
        old=load(previous)
        assert old['asOf']<=data['asOf'] and dates[:len(old['dates'])]==old['dates']
        assert len(data['series'])>=.98*len(old['series'])
        for k in data['held']:
            if k in old['prices'] and data['opening'][k]==old['opening'][k]:
                data['prices'][k]=old['prices'][k]
    teams={norm(p['latest']['team']) for p in load(public/'portal_factual_data.json')['players'].values() if p['latest']['season']==2027}
    games=collections.defaultdict(set)
    for f in (public/'portal_game_logs_2027').glob('games_*.json'):
        for k,rows in load(f)['players'].items():
            games[k].update(r[2] for r in rows if r[0]==2027 and r[9]>0 and norm(r[4]) in teams)
    changes=0
    for k,price in data['prices'].items():
        assert k.isdigit() and type(price)==int and 5000<=price<=20000000
        if k in data['held']:continue
        a=data['series'][k]
        assert len(a)==len(dates) and a[-1]==price
        last=data['opening'][k]
        start=data['start'][k]
        prior='2026-10-01'
        for day,value in zip(dates,a):
            if day<start:
                assert value is None
                continue
            assert type(value)==int and 5000<=value<=20000000
            if value!=last:
                assert any(prior<t<=day for t in games[k]),(k,day)
                changes+=1
            last,prior=value,day
    print('Checked dates, series, movements',len(dates),len(data['series']),changes)
    if previous:path.write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
if __name__=='__main__':check(*map(Path,sys.argv[1:]))
