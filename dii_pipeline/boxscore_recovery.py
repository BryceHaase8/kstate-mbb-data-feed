"""Recover omitted team-only rows using independently published official box scores."""
import re
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
from scrape_d2 import ADD,STATS,txt,number,norm,display_name

BOX_HEAD=['#','player','gs','min','fg','3pt','ft','orb-drb','reb','pf','a','to','blk','stl']
TEAM_ONLY={'oreb','dreb','reb','pf','tov'}
def pair(x):
    m=re.fullmatch(r'\s*(\d+)\s*[-–]\s*(\d+)\s*',x)
    if not m:raise ValueError('invalid pair '+x)
    return int(m[1]),int(m[2])
def cells(tr):return [txt(x) for x in tr.find_all(['td','th'],recursive=False)]
def box_values(v):
    if len(v)!=15:raise ValueError('unexpected box row width')
    d=dict(zip(('minutes','reb','pf','ast','tov','blk','stl','pts'),[number(v[i]) for i in (3,8,9,10,11,12,13,14)]))
    for i,keys in [(4,('fgm','fga')),(5,('fg3m','fg3a')),(6,('ftm','fta')),(7,('oreb','dreb'))]:
        d.update(zip(keys,pair(v[i])))
    if any(d[k] is None or d[k]<0 for k in ADD):raise ValueError('invalid box count')
    if d['oreb']+d['dreb']!=d['reb'] or 2*d['fgm']+d['fg3m']+d['ftm']!=d['pts']:raise ValueError('invalid box arithmetic')
    return d
def parse_box(html,alias):
    s=BeautifulSoup(html,'html.parser')
    score=s.select_one('table[aria-label="Game scoreboard"]')
    if not score:return parse_legacy_box(s,alias)
    scores=[cells(tr) for tr in score.select('tbody tr')]
    if len(scores)!=2:raise ValueError('unexpected scoreboard')
    indexes=[i for i,v in enumerate(scores) if v and norm(v[0])==norm(alias)]
    if len(indexes)!=1:raise ValueError('could not uniquely match school in game scoreboard')
    idx=indexes[0]
    tables=[]
    for t in s.select('table'):
        head=t.select('thead tr')
        if head and [v.lower() for v in cells(head[-1])]==BOX_HEAD+['pts']:tables.append(t)
    if len(tables)!=2:raise ValueError('unexpected game table count')
    totals=[];teamrows=[];playerrows=[]
    for i,t in enumerate(tables):
        rows=[cells(tr) for tr in t.select('tbody tr, tfoot tr')]
        final=[box_values(v) for v in rows if v and v[0].lower() in ('total','totals')]
        if len(final)!=1 or final[0]['pts']!=number(scores[i][-1]):raise ValueError('box score totals do not match scoreboard')
        explicit=[box_values(v) for v in rows if len(v)>1 and (v[0].upper()=='TM' or v[1].lower()=='team')]
        if len(explicit)!=1:raise ValueError('missing explicit team-only row')
        raw=[v for v in rows if len(v)==15 and v[0].isdigit()]
        ordinary=[box_values(v) for v in raw]
        playerrows.append([dict(name=display_name(v[1]),jersey=v[0],gp=1,gs=int(v[2]=='*'),**d) for v,d in zip(raw,ordinary)])
        if not ordinary or any(sum(r[k] for r in ordinary+explicit)!=final[0][k] for k in ADD):raise ValueError('box score does not reconcile')
        totals.append(final[0]);teamrows.append(explicit[0])
    return totals[idx],totals[1-idx],teamrows[idx],playerrows[idx]
def parse_legacy_box(s,alias):
    tables=[]
    for t in s.select('table'):
        head=t.select('thead tr')
        if head:
            h=[v.lower() for v in cells(head[-1])]
            if h==['##']+BOX_HEAD[1:]+['pts']:tables.append(t)
    if len(tables)!=2:raise ValueError('legacy box table count')
    names=[];totals=[];teamrows=[];playerrows=[]
    for t in tables:
        cap=txt(t.caption)
        m=re.fullmatch(r'(.+)\s+(\d+)',cap)
        if not m:raise ValueError('legacy box caption missing score')
        names.append(norm(m[1]));p=[];team=[];total=[]
        for tr in t.select('tbody tr, tfoot tr'):
            raw=tr.find_all(['td','th'],recursive=False);v=cells(tr)
            if len(v)!=15:continue
            if v[0].upper()=='TM':
                team.append(box_values(v));continue
            if v[1].lower() in ('totals','total'):
                total.append(box_values(v));continue
            if not v[0].isdigit():continue
            a=raw[1].find('a')
            if a:name=txt(a)
            else:
                for el in raw[1].select('.mobile-jersey-number'):el.extract()
                name=txt(raw[1])
            p.append(dict(name=display_name(name),jersey=v[0],gp=1,gs=int(v[2]=='*'),**box_values(v)))
        if len(total)!=1 or len(team)!=1 or not p or total[0]['pts']!=int(m[2]):raise ValueError('legacy box missing totals or team row')
        if any(sum(x[k] for x in p+team)!=total[0][k] for k in ADD):raise ValueError('legacy box totals do not reconcile')
        totals.append(total[0]);teamrows.append(team[0]);playerrows.append(p)
    indexes=[i for i,n in enumerate(names) if n==norm(alias)]
    if len(indexes)!=1:raise ValueError('legacy box school identity not unique')
    i=indexes[0]
    return totals[i],totals[1-i],teamrows[i],playerrows[i]

def collect_team_only(client,base,season,alias,expected):
    schedule=client.get(base+'/sports/mens-basketball/schedule/'+season)
    s=BeautifulSoup(schedule.text,'html.parser')
    urls={}
    for a in s.select('a[href]'):
        u=urljoin(schedule.url,a['href']);p=urlparse(u)
        m=re.search(r'/boxscore/(\d+)/?$',p.path)
        if m and p.hostname==urlparse(base).hostname and '/sports/mens-basketball/stats/' in p.path:urls[m[1]]=u
    # Some schedules include exhibitions. Do not guess which to exclude.
    if len(urls)!=expected:raise ValueError(f'expected {expected} completed games, found {len(urls)} unique box scores')
    sums=[{k:0 for k in ADD} for _ in range(3)]
    gameplayers=[]
    for u in urls.values():
        box=parse_box(client.get(u).text,alias)
        gameplayers.append(box[3])
        for dest,row in zip(sums,box[:3]):
            for k in ADD:dest[k]+=row[k]
    if any(sums[2][k] for k in ADD if k not in TEAM_ONLY):raise ValueError('unexpected team-only counting stats')
    return sums, list(urls.values()), gameplayers
