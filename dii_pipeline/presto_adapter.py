"""PrestoSports adapter, with explicit source totals and fail-closed reconciliation."""
import re
from urllib.parse import urljoin,urlparse
from bs4 import BeautifulSoup
from scrape_d2 import ADD,STATS,txt,number,norm,height,weight
from boxscore_recovery import pair

SH=['name','yr','pos','gp','gs','min','fg','pct','3pt','pct','ft','pct','pts']
BC=['name','yr','pos','gp','gs','min','off','def','reb','pf','dq','ast','to','a/to','stl','blk']
SOURCES={
 '510':('https://www.gonorthwood.com','northwood','Northwood'),
 '1460':('https://wildcats.athletics.wilmu.edu','wilmingtondel','Wilmington (Del.)'),
}
def cells(tr):return [txt(x) for x in tr.find_all(['td','th'],recursive=False)]
def table_rows(html,header):
    s=BeautifulSoup(html,'html.parser')
    matches=[]
    for t in s.select('table'):
        rows=[cells(tr) for tr in t.select('tr')]
        if rows and rows[0][0].lower() in ('#','no.') and [x.lower() for x in rows[0][1:]]==header:
            matches.append(rows[1:])
    if not matches:raise ValueError('Presto totals table not found: '+header[6])
    # The overall table is first; conference-only tables follow.
    return matches[0]
def parse_count(x,allow_dash=False):
    if allow_dash and x=='-':return 0
    n=number(x)
    if n is None or n<0:raise ValueError('invalid published count '+x)
    return n
def normalize_row(v,width):
    if v[0].lower() in ('totals','opponent','opponents'):v=['',*v]
    if len(v)!=width:raise ValueError('Presto row width mismatch')
    return v
def parse_totals(shoot,control):
    sides=[];tables=[]
    for html,header in [(shoot,SH),(control,BC)]:
        rows={}
        for raw in table_rows(html,header):
            if not raw or not any(raw):continue
            v=normalize_row(raw,len(header)+1)
            name=v[1];side=name.lower()
            if side in ('totals','opponent','opponents'):key=('side','team' if side=='totals' else 'opponents')
            else:key=('player',norm(name),v[0].lstrip('0'))
            if key in rows:raise ValueError('duplicate Presto row key')
            rows[key]=v
        tables.append(rows)
    a,b=tables
    if a.keys()!=b.keys():raise ValueError('Presto shooting and ball control player sets differ')
    p=[];roster=[];totals={}
    for key,v in a.items():
        w=b[key]
        if v[:7]!=w[:7]:raise ValueError('Presto games/minutes identity mismatch')
        is_team=key[0]=='side'
        if not is_team and v[4]=='-':
            if any(x!='-' for x in w[4:7]) or v[7]!='0-0' or v[9]!='0-0' or v[11]!='0-0' or v[13]!='0':raise ValueError('unplayed Presto row has production')
            roster.append(dict(name=v[1],jersey=v[0],position=v[3],**{'class':v[2]},player_source_id=''))
            continue
        d=dict(gp=parse_count(v[4]),gs=None if is_team else parse_count(v[5],True),minutes=parse_count(v[6]),pts=parse_count(v[13]))
        for i,ks in [(7,('fgm','fga')),(9,('fg3m','fg3a')),(11,('ftm','fta'))]:d.update(zip(ks,pair(v[i])))
        d.update({k:parse_count(w[i]) for i,k in [(7,'oreb'),(8,'dreb'),(9,'reb'),(10,'pf'),(12,'ast'),(13,'tov'),(15,'stl'),(16,'blk')]})
        if d['oreb']+d['dreb']!=d['reb'] or 2*d['fgm']+d['fg3m']+d['ftm']!=d['pts']:raise ValueError('Presto count arithmetic mismatch')
        if not(0<=d['fg3m']<=d['fg3a']<=d['fga'] and d['fg3m']<=d['fgm']<=d['fga'] and d['ftm']<=d['fta'] and d['fgm']-d['fg3m']<=d['fga']-d['fg3a']):raise ValueError('Presto shooting mismatch')
        if is_team:totals[key[1]]=d;continue
        if d['gs']>d['gp']:raise ValueError('starts exceed games')
        r=dict(name=v[1],jersey=v[0],position=v[3],**{'class':v[2]},player_source_id='')
        roster.append(r);p.append({**r,**d,'source_row_count':1,'gp_gs_status':'source_reported'})
    if not p or set(totals)!= {'team','opponents'}:raise ValueError('missing Presto published totals')
    if any(x['gp']>totals['team']['gp'] for x in p):raise ValueError('player games exceed team games')
    return p,totals,roster
def parse_roster(html,url):
    s=BeautifulSoup(html,'html.parser');out=[]
    for t in s.select('table'):
        head=t.select_one('thead tr')
        if not head:continue
        h=[x.lower().rstrip('.') for x in cells(head)]
        if not {'name','ht','wt'}.issubset(h):continue
        if 'no' not in h:continue
        for tr in t.select('tbody tr'):
            cs=tr.find_all(['td','th'],recursive=False)
            if len(cs)!=len(h):continue
            vals={}
            for k,el in zip(h,cs):
                v=txt(el);v=re.sub(r'^[^:]{1,35}:\s*','',v) if k!='name' else v
                vals[k]=v
            a=cs[h.index('name')].find('a')
            name=txt(a) or vals['name']
            if not name:continue
            out.append(dict(name=name,jersey=vals['no'],position=vals.get('pos',''),height_in=height(vals['ht']),weight_lb=weight(vals['wt']),**{'class':vals.get('yr',vals.get('cl',''))},hometown=vals.get('hometown/high school',''),previous_school=vals.get('previous',''),bio_url=urljoin(url,a.get('href','')) if a else '',player_source_id=''))
        if out:break
    if not out:raise ValueError('Presto roster not found')
    return out
def box_team_only(html,alias):
    s=BeautifulSoup(html,'html.parser')
    head=['player','min','fgm-a','3pm-a','ftm-a','oreb','dreb','reb','ast','stl','blk','to','pf','pts']
    tables=[]
    for t in s.select('table'):
        h=t.select_one('thead tr')
        if h and [x.lower() for x in cells(h)]==head:tables.append(t)
    # First two tables are full game; later tables are half-specific.
    if len(tables)<2:raise ValueError('Presto full-game tables missing')
    matches=[t for t in tables[:2] if norm(txt(t.caption))==norm(alias)]
    if len(matches)!=1:raise ValueError('Presto game school identity mismatch')
    t=matches[0];team=[];total=[];ordinary=[]
    for tr in t.select('tbody tr,tfoot tr'):
        v=cells(tr)
        if len(v)!=14:continue
        label=v[0].lower()
        if not label:continue
        is_tm=label.startswith('tm - team')
        is_total=label=='totals'
        if not(is_tm or is_total or re.match(r'^\d+\s*-',label)):continue
        d={}
        for idx,ks in [(2,('fgm','fga')),(3,('fg3m','fg3a')),(4,('ftm','fta'))]:
            d.update(zip(ks,(0,0) if is_tm and not v[idx] else pair(v[idx])))
        for idx,k in [(5,'oreb'),(6,'dreb'),(7,'reb'),(8,'ast'),(9,'stl'),(10,'blk'),(11,'tov'),(12,'pf'),(13,'pts')]:
            d[k]=0 if is_tm and not v[idx] else parse_count(v[idx])
        if is_tm:team.append(d)
        elif is_total:total.append(d)
        else:ordinary.append(d)
    keys=[k for k in ADD if k!='minutes']
    if len(team)!=1 or len(total)!=1 or not ordinary or any(sum(r[k] for r in ordinary+team)!=total[0][k] for k in keys):raise ValueError('Presto game totals fail reconciliation')
    return team[0],total[0]
def collect(client,tid,season):
    base,slug,alias=SOURCES[tid]
    src=base+'/sports/mbkb/'+season+'/teams/'+slug
    if tid=='510':
        su=src+'?tmpl=brief-category-template&pos=st&r=0'
        bu=src+'?tmpl=brief-category-template&pos=bt&r=0'
    else:su=bu=src+'?view=lineup'
    a=client.get(su).text;b=a if bu==su else client.get(bu).text
    p,totals,small=parse_totals(a,b)
    delta={k:totals['team'][k]-sum(r[k] for r in p) for k in ADD}
    if any(delta.values()):
        if any(v<0 or (v and k not in ('oreb','dreb','reb','pf','tov')) for k,v in delta.items()):raise ValueError('Presto non-team residual '+str(delta))
        schedule=client.get(src+'?view=gamelog')
        soup=BeautifulSoup(schedule.text,'html.parser')
        urls=sorted({urljoin(schedule.url,a['href']) for a in soup.select('a[href]') if '/sports/mbkb/'+season+'/boxscores/' in a['href'] and urlparse(urljoin(schedule.url,a['href'])).hostname==urlparse(base).hostname})
        if len(urls)!=totals['team']['gp']:raise ValueError('Presto game count mismatch: '+str(len(urls)))
        acc={k:0 for k in ADD if k!='minutes'};full=acc.copy()
        for url in urls:
            tr,tt=box_team_only(client.get(url).text,alias)
            for k in acc:acc[k]+=tr[k];full[k]+=tt[k]
        if any(acc[k]!=delta[k] or full[k]!=totals['team'][k] for k in acc):raise ValueError('Presto team-only box sums do not reconcile')
        totals['team'].update(team_only_source='verified_game_box_scores',team_only_box_urls='|'.join(urls),**{'team_only_'+k:v for k,v in acc.items()})
    return p,totals,small,su,bu
