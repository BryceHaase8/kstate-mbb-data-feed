#!/usr/bin/env python3
"""One-time national DII coverage probe. No production writes."""
import argparse,csv,json,re,time,os,unicodedata
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime,timezone
from urllib.parse import urlparse,urljoin
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

API='https://web3.ncaa.org/directory/api/directory/memberList?type=12&division=II&sportCode=MBB'
UA='D2MBBResearch/0.1 (basketball statistics research)'
LABELS={'GP':'gp','GS':'gs','MIN':'minutes','FGM':'fgm','FGA':'fga','3PT':'fg3m','3PTA':'fg3a','FTM':'ftm','FTA':'fta','PTS':'pts','OFF REB':'oreb','DEF REB':'dreb','REB':'reb','PF':'pf','AST':'ast','TO':'tov','STL':'stl','BLK':'blk'}
STATS=list(LABELS.values())
ADD=[k for k in STATS if k not in ('gp','gs')]
def txt(x): return x.get_text(' ',strip=True) if x else ''
def number(x):
    try:return int(str(x).replace(',','').strip())
    except (ValueError,TypeError):return None
def ratio(a,b):return round(a/b,6) if b else None
def norm(x):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',x).encode('ascii','ignore').decode().lower())
def display_name(x):
    if ',' in x:
        a,b=x.split(',',1);return b.strip()+' '+a.strip()
    return x
def height(x):
    m=re.fullmatch(r'\s*(\d+)\s*[\'′-]\s*(\d+)\s*["″]?\s*',x)
    if m:
        h=int(m[1])*12+int(m[2])
        if int(m[2])<12 and 55<=h<=100:return h
def weight(x):
    m=re.search(r'\b(\d{2,3})\b',x)
    if m and 90<=int(m[1])<=400:return int(m[1])
def write_csv(p,rows,fields=None):
    p.parent.mkdir(parents=True,exist_ok=True)
    fields=fields or list(dict.fromkeys(k for row in rows for k in row))
    tmp=p.with_suffix('.tmp')
    with tmp.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    os.replace(tmp,p)
class Client:
    def __init__(self):
        self.s=requests.Session();self.s.headers.update({'User-Agent':UA,'Accept':'*/*'})
        self.robots={};self.last={};self.delays={}
    def request(self,url):
        domain=(urlparse(url).hostname or '').lower().removeprefix('www.')
        for attempt in range(2):
            time.sleep(max(0,self.delays.get(domain,1.5)-(time.monotonic()-self.last.get(domain,0))))
            self.last[domain]=time.monotonic()
            try:
                r=self.s.get(url,timeout=(8,20),allow_redirects=False)
                if r.status_code in (429,500,502,503,504) and attempt==0:
                    retry=r.headers.get('Retry-After','')
                    if retry.isdigit() and int(retry)>60: r.raise_for_status()
                    time.sleep(max(3,int(retry) if retry.isdigit() else 0));continue
                r.raise_for_status();return r
            except (requests.ConnectionError,requests.Timeout):
                if attempt:raise
                time.sleep(3)
    def get(self,url,depth=0):
        if depth>4:raise ValueError('too many redirects')
        u=urlparse(url);root=f'{u.scheme}://{u.netloc}'
        if u.scheme not in ('http','https') or not u.hostname:raise ValueError('invalid URL')
        if root not in self.robots:
            rp=RobotFileParser()
            try:
                r=self.request(root+'/robots.txt')
                if 300<=r.status_code<400:raise ValueError('robots.txt redirect needs review')
                rp.parse(r.text.splitlines())
            except requests.HTTPError as e:
                if e.response.status_code not in (404,410):raise
                rp.parse([])
            self.robots[root]=rp
            domain=(u.hostname or '').lower().removeprefix('www.')
            self.delays[domain]=max(self.delays.get(domain,1.5),rp.crawl_delay(UA) or rp.crawl_delay('*') or 0)
        if not self.robots[root].can_fetch(UA,url):raise ValueError('robots.txt disallows URL')
        r=self.request(url)
        if 300<=r.status_code<400:
            target=urljoin(url,r.headers.get('Location',''))
            if urlparse(target).netloc.removeprefix('www.')!=u.netloc.removeprefix('www.'):raise ValueError('cross-domain redirect requires override: '+target)
            return self.get(target,depth+1)
        return r
def discover(client):
    d=client.get(API).json()
    if not isinstance(d,list):raise ValueError('directory response not a list')
    rows=[]
    for x in d:
        if x.get('division')!=2:continue
        site=(x.get('athleticWebUrl') or '').strip()
        if site and '://' not in site:site='https://'+site
        rows.append(dict(team_id=str(x['orgId']),team=x['nameOfficial'],conference=x.get('conferenceName') or 'Independent',region=x.get('sportRegion'),state=(x.get('memberOrgAddress') or {}).get('state'),academic_year=x.get('academicYear'),athletics_url=site.rstrip('/'),provisional=x.get('provisionalMember')))
    if len(rows)<250 or len({r['team_id'] for r in rows})!=len(rows):raise ValueError('incomplete or duplicate directory')
    return sorted(rows,key=lambda r:int(r['team_id']))
def row_stats(tr):
    d={}
    for cell in tr.select('[data-label]'):
        label=cell['data-label'].strip().upper()
        if label=='FT':label='FTM'
        if label in LABELS:
            key=LABELS[label];value=number(txt(cell))
            if key in d and d[key]!=value:raise ValueError('conflicting stat label '+label)
            d[key]=value
    return {k:d.get(k) for k in STATS}
def parse_stats(html,box_evidence=None):
    s=BeautifulSoup(html,'html.parser')
    t=next((t for t in s.select('table') if 'overall individual statistics' in txt(t.caption).lower()),None)
    if t is None:return parse_nextgen_stats(s,box_evidence)
    players=[];team_rows=[];totals={}
    for tr in t.select('tbody tr'):
        c=tr.find_all(['td','th'],recursive=False)
        if len(c)<3:continue
        a=c[1].select_one('a[data-player-id],a');name=txt(a) or txt(c[1]);jersey=txt(c[0]);d=row_stats(tr)
        if jersey.upper()=='TM' or name.lower()=='team' or name.lower().startswith('team tm'):
            team_rows.append(d);continue
        if not name or d['gp'] is None:raise ValueError('unexpected player row')
        players.append(dict(player_source_id=(a.get('data-player-id') or '') if a else '',name=display_name(name),jersey=jersey,**d))
    for tr in t.select('tfoot tr'):
        c=tr.find_all(['td','th'],recursive=False)
        if len(c)>1 and txt(c[1]).lower() in ('total','totals','opponents'):
            totals['opponents' if txt(c[1]).lower()=='opponents' else 'team']=row_stats(tr)
    if not players or 'team' not in totals:raise ValueError('no players or official totals')
    if box_evidence is not None:
        sums,urls,gameplayers=box_evidence
        if any(totals[side][k]!=sums[i][k] for i,side in enumerate(('team','opponents')) for k in ADD):raise ValueError('independent game totals disagree with season totals')
        if totals['team']['gp']!=len(urls):raise ValueError('box score game count mismatch')
        if team_rows:
            if any(sum(r[k] for r in team_rows)!=sums[2][k] for k in ADD):raise ValueError('published team-only row differs from game totals')
        else:team_rows.append(sums[2])
        totals['team'].update(team_only_source='verified_game_box_scores',team_only_box_urls='|'.join(urls))
        totals['team'].update({'team_only_'+k:sums[2][k] for k in ADD})
    errors=[]
    for k in ADD:
        v=[p[k] for p in players+team_rows];expected=totals['team'][k]
        if expected is None or None in v:errors.append(k+': missing')
        elif sum(v)!=expected:errors.append(f'{k}: {sum(v)} != {expected}')
    for p in players:
        if all(p[k] is not None for k in ('fgm','fga','fg3m','fg3a','ftm','fta','pts')):
            if not (0<=p['fg3m']<=p['fg3a']<=p['fga'] and p['fg3m']<=p['fgm']<=p['fga'] and 0<=p['ftm']<=p['fta'] and p['fgm']-p['fg3m']<=p['fga']-p['fg3a'] and 2*p['fgm']+p['fg3m']+p['ftm']==p['pts']):errors.append(p['name']+': invalid shooting')
        if p['gs'] is not None and p['gs']>p['gp']:errors.append(p['name']+': starts > games')
    if errors:raise ValueError('reconciliation failed: '+'; '.join(errors))
    # Reconcile raw rows FIRST. A shared source ID with matching name can
    # represent split source records; do not assume their games are disjoint.
    players=combine_split_rows(players,totals['team'].get('gp'),box_evidence[2] if box_evidence else None)
    return players,totals
NEXTGEN_HEADERS=['#','Player','GP','GS','MIN','AVG','PTS','AVG','FGM','FGA','FG%','3PT','3PTA','3PT%','FTM','FTA','FT%','OFF','DEF','TOT','AVG','PF','AST','TO','STL','BLK']
NEXTGEN_MAP={2:'GP',3:'GS',4:'MIN',6:'PTS',8:'FGM',9:'FGA',11:'3PT',12:'3PTA',14:'FTM',15:'FTA',17:'OFF REB',18:'DEF REB',19:'REB',21:'PF',22:'AST',23:'TO',24:'STL',25:'BLK'}
def parse_nextgen_stats(s,box_evidence=None):
    # Only accept the exact published cumulative-table schema and both totals.
    matches=[]
    for t in s.select('table'):
        head=t.select('thead tr')
        if head and [txt(x) for x in head[-1].find_all('th',recursive=False)]==NEXTGEN_HEADERS:
            matches.append(t)
    if len(matches)!=1:raise ValueError('SIDEARM cumulative table not found or ambiguous nextgen table')
    t=matches[0]
    # Adapt source markup into the already validated legacy parser; no
    # invented stats or totals. Keep the same reconciliation and identity checks.
    t.insert(0,s.new_tag('caption'));t.caption.string='Overall Individual Statistics'
    for tr in t.select('tbody tr, tfoot tr'):
        cells=tr.find_all(['td','th'],recursive=False)
        if len(cells)!=len(NEXTGEN_HEADERS):raise ValueError('nextgen row width mismatch')
        if tr.find_parent('tfoot'):
            label=txt(cells[0])
            if label in ('Total','Totals','Opponents'):
                cells[0].clear();cells[1].clear();cells[1].string=label
        elif txt(cells[0]).upper() in ('TEAM','TM') or txt(cells[1]).lower()=='team':
            cells[0].clear();cells[0].string='TM';cells[1].clear();cells[1].string='Team'
        else:
            a=cells[1].find('a')
            if a:
                m=re.search(r'/(\d+)/?$',a.get('href',''))
                if m:a['data-player-id']=m[1]
        for idx,label in NEXTGEN_MAP.items():cells[idx]['data-label']=label
    return parse_stats(str(t),box_evidence)

def combine_split_rows(players,team_gp,gameplayers=None):
    groups={}
    for i,p in enumerate(players):
        key=('id',p['player_source_id']) if p['player_source_id'] else ('row',i)
        groups.setdefault(key,[]).append(p)
    result=[]
    for group in groups.values():
        if len(group)==1:
            result.append({**group[0],'source_row_count':1,'gp_gs_status':'source_reported'})
            continue
        if len({norm(p['name']) for p in group})!=1:
            raise ValueError('duplicate player ID with conflicting names')
        fingerprints=[tuple(p[k] for k in STATS) for p in group]
        if len(set(fingerprints))!=len(fingerprints):
            raise ValueError('duplicate player ID with identical statistical rows; requires review')
        if any(p[k] is None for p in group for k in STATS):
            raise ValueError('split player row has missing values')
        gp=sum(p['gp'] for p in group);gs=sum(p['gs'] for p in group)
        if (team_gp is None or gp>team_gp or gs>gp) and gameplayers is None:
            raise ValueError('split player game counts inconsistent with team schedule')
        merged={**group[0],**{k:sum(p[k] for p in group) for k in ADD}}
        # Additive totals are reconciled; GP/GS and per-game rates remain blank
        # pending game-log verification. Preserve raw sums for audit.
        merged.update(gp=None,gs=None,source_gp_sum=gp,source_gs_sum=gs,
                      source_row_count=len(group),gp_gs_status='split_rows_unverified')
        if gameplayers is not None:
            found=[]
            for game in gameplayers:
                matches=[p for p in game if norm(p['name'])==norm(merged['name'])]
                if len(matches)>1:raise ValueError('ambiguous player identity in game box score')
                found.extend(matches)
            if not found or any(sum(r[k] for r in found)!=merged[k] for k in ADD):raise ValueError('split player cumulative totals do not reconcile with individual game rows')
            merged.update(gp=len(found),gs=sum(r['gs'] for r in found),gp_gs_status='verified_game_box_scores')
        result.append(merged)
    return result
def parse_roster(html,url):
    s=BeautifulSoup(html,'html.parser');rows=[]
    for li in s.select('li.sidearm-roster-player'):
        def field(c):return txt(li.select_one('.sidearm-roster-player-'+c))
        a=li.select_one('.sidearm-roster-player-name h3 a, .sidearm-roster-player-name a')
        name=txt(a)
        if not name:continue
        im=li.select_one('.sidearm-roster-player-image img');pic=(im.get('data-src') or im.get('src') or '') if im else ''
        bio=a.get('href') or li.get('data-player-url') or ''
        m=re.search(r'/(\d+)/?$',bio)
        pid=li.get('data-player-id') or (m[1] if m else '')
        rows.append(dict(player_source_id=pid,name=name,jersey=field('jersey-number'),position=field('position-long-short') or field('position'),height_in=height(field('height')),weight_lb=weight(field('weight')),**{'class':field('academic-year')},hometown=field('hometown'),previous_school=field('previous-school') or field('previousschool'),high_school=field('highschool'),bio_url=urljoin(url,bio) if bio else '',headshot_url=urljoin(url,pic) if pic else ''))
    if not rows:rows=parse_nextgen_roster(s,url)
    if not rows:raise ValueError('SIDEARM roster cards not found')
    ids=[r['player_source_id'] for r in rows if r['player_source_id']]
    if len(ids)!=len(set(ids)):raise ValueError('duplicate roster IDs')
    return rows
def parse_nextgen_roster(s,url):
    rows=[]
    for li in s.select('[data-test-id="roster-view-type-list__list-item"]'):
        a=li.select_one('[data-test-id="s-person-details__personal-single-line-person-link"]')
        if not a:continue
        name=txt(a);bio=a.get('href','');m=re.search(r'/(\d+)/?$',bio)
        if not name or not m:continue
        def value(selector):
            el=li.select_one(selector)
            if not el:return ''
            for hidden in el.select('.sr-only'):hidden.extract()
            return txt(el)
        pos=value('[data-test-id="s-person-details__bio-stats-person-position-short"]')
        yr=value('[data-test-id="s-person-details__bio-stats-person-title"]')
        h=value('[data-test-id="s-person-details__bio-stats-person-season"]').replace("''",'"')
        im=li.select_one('img[data-test-id="s-image-resized__img"]')
        rows.append(dict(player_source_id=m[1],name=name,jersey=value('.s-stamp__text'),position=pos,height_in=height(h),weight_lb=None,**{'class':yr},hometown=value('[data-test-id="s-person-card-list__content-location-person-hometown"]'),previous_school=value('[data-test-id="s-person-card-list__content-location-person-high-school"]'),high_school='',bio_url=urljoin(url,bio),headshot_url=urljoin(url,im.get('src','')) if im else ''))
    return rows

def enrich(p):
    for k in ['pts','reb','ast','stl','blk','tov','oreb','dreb','minutes']:
        p[k+'_pg']=ratio(p[k],p['gp'])
        if k!='minutes':p[k+'_per40']=ratio(40*p[k],p['minutes'])
    p['fg2m']=p['fgm']-p['fg3m'];p['fg2a']=p['fga']-p['fg3a']
    for k in ['fg','fg2','fg3','ft']:p[k+'_pct']=ratio(p[k+'m'],p[k+'a'])
    p['efg_pct']=ratio(p['fgm']+.5*p['fg3m'],p['fga']);p['ts_pct_est']=ratio(p['pts'],2*(p['fga']+.44*p['fta']))
    return p
def join(players,roster):
    ids={r['player_source_id']:r for r in roster if r['player_source_id']};used=set();out=[]
    for p in players:
        r=ids.get(p['player_source_id']);method='id' if r else 'unmatched'
        if not r:
            m=[x for x in roster if norm(x['name'])==norm(p['name']) and x.get('jersey','').lstrip('0')==p.get('jersey','').lstrip('0')]
            if len(m)==1:r=m[0];method='name_jersey'
        if r:
            used.add(id(r));p={**p,**{k:v for k,v in r.items() if v not in ('',None)},'stats_source_id':p['player_source_id']}
        out.append(enrich({**p,'roster_match':method,'stats_status':'reported'}))
    for r in roster:
        if id(r) not in used:out.append({**r,'roster_match':'roster_only','stats_status':'not_reported',**{k:None for k in STATS}})
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--season',default='2026-27');ap.add_argument('--out',type=Path,default=Path('output'));ap.add_argument('--shard',type=int,default=0);ap.add_argument('--shards',type=int,default=1);ap.add_argument('--directory',type=Path);ap.add_argument('--discover-only',action='store_true');ap.add_argument('--workers',type=int,choices=(1,2,3),default=1);ap.add_argument('--team-id',action='append',default=[]);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);c=Client()
    teams=list(csv.DictReader(a.directory.open(encoding='utf-8'))) if a.directory else discover(c)
    write_csv(a.out/'d2_teams.csv',teams)
    if a.discover_only:return
    overrides={}
    if Path('overrides.csv').exists():
        with open('overrides.csv',encoding='utf-8') as f:overrides={x['team_id']:x for x in csv.DictReader(f)}
    audit=[];players=[];rosters=[];totals=[]
    def collect(t):
        c=Client()
        tid=t['team_id'];o=overrides.get(tid,{})
        base=(o.get('athletics_url') or t.get('athletics_url') or '').rstrip('/')
        su=(o.get('stats_url_template') or base+'/sports/mens-basketball/stats/{season}').format(season=a.season)
        ru=(o.get('roster_url_template') or base+'/sports/mens-basketball/roster/{season}').format(season=a.season)
        q=dict(team_id=tid,team=t['team'],stats_url=su,roster_url=ru,stats_status='failed',roster_status='not_attempted',stat_players=0,roster_players=0,stats_error='',roster_error='')
        p=[];r=[];tt={}
        if tid in ('510','1460'):
            from presto_adapter import SOURCES,collect as collect_presto,parse_roster as parse_presto_roster
            base,slug,_=SOURCES[tid]
            su=base+'/sports/mbkb/'+a.season+'/teams/'+slug
            ru=base+'/sports/mbkb/'+a.season+'/roster'
            q.update(stats_url=su,roster_url=ru,source_provider='prestosports')
            try:
                p,tt,small,shoot_url,control_url=collect_presto(c,tid,a.season)
                q.update(stats_status='validated',stat_players=len(p),stats_url=shoot_url,control_url=control_url)
                su=shoot_url
            except Exception as e:q['stats_error']=str(e)
            try:
                rr=c.get(ru);r=parse_presto_roster(rr.text,rr.url);q.update(roster_status='parsed',roster_players=len(r))
            except Exception as e:q.update(roster_status='failed',roster_error=str(e))
        elif base:
            try:
                raw=c.get(su).text
                try:p,tt=parse_stats(raw)
                except ValueError as err:
                    aliases={'598':'St. Cloud St.','423':'Millersville','237':'Fort Valley St.','100':'Cal State LA','30151':'Shorter','30244':'Edward Waters'}
                    if tid not in aliases or not any(x in str(err) for x in ('reconciliation failed:','split player game counts inconsistent')):raise
                    from boxscore_recovery import collect_team_only
                    soup=BeautifulSoup(raw,'html.parser')
                    tbl=[t for t in soup.select('table') if t.select('thead tr') and [txt(x) for x in t.select('thead tr')[-1].find_all('th',recursive=False)]==NEXTGEN_HEADERS]
                    if len(tbl)==1:
                        footer=[tr for tr in tbl[0].select('tfoot tr') if txt(tr.find(['td','th'])).lower() in ('total','totals')]
                        if len(footer)!=1:raise
                        gp=number(txt(footer[0].find_all(['td','th'],recursive=False)[2]))
                    else:
                        legacy=next((t for t in soup.select('table') if 'overall individual statistics' in txt(t.caption).lower()),None)
                        if legacy is None:raise
                        footer=[tr for tr in legacy.select('tfoot tr') if len(tr.find_all(['td','th'],recursive=False))>1 and txt(tr.find_all(['td','th'],recursive=False)[1]).lower() in ('total','totals')]
                        if len(footer)!=1:raise
                        gp=row_stats(footer[0])['gp']
                    if not gp:raise
                    evidence=collect_team_only(c,base,a.season,aliases[tid],gp)
                    p,tt=parse_stats(raw,evidence)
                q.update(stats_status='validated',stat_players=len(p))
            except Exception as e:q['stats_error']=str(e)
            try:
                rr=c.get(ru);r=parse_roster(rr.text,rr.url);q.update(roster_status='parsed',roster_players=len(r))
            except Exception as e:q.update(roster_status='failed',roster_error=str(e))
        else:q['stats_error']='no athletics website'
        common=dict(team_id=tid,team=t['team'],conference=t['conference'],season=a.season,stats_url=su,roster_url=ru,fetched_at=datetime.now(timezone.utc).isoformat(),source_provider=q.get('source_provider','sidearm'))
        pp=[{**common,**z,'player_key':tid+':'+(z.get('player_source_id') or norm(z['name'])+':'+z.get('jersey',''))} for z in join(p,r)]
        return q,pp,[{**common,**z} for z in r],[{**common,'side':side,**z} for side,z in tt.items()]
    chosen=[t for t in teams if t['team_id'] in a.team_id] if a.team_id else teams[a.shard::a.shards]
    if a.team_id and len(chosen)!=len(set(a.team_id)):raise ValueError('unknown pilot team ID')
    # Distinct hostnames only: each host has its own sequential client and crawl delay.
    hosts=[]
    for t in teams:
        o=overrides.get(t['team_id'],{})
        base=o.get('athletics_url') or t.get('athletics_url') or ''
        for u in [base,o.get('stats_url_template') or base,o.get('roster_url_template') or base]:
            if u:hosts.append(((urlparse(u).hostname or '').lower().removeprefix('www.'),t['team_id']))
    owners={}
    for host,tid in hosts:
        if host in owners and owners[host]!=tid:raise ValueError('shared domain requires serial host grouping: '+host)
        owners[host]=tid
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(collect,t) for t in chosen]
        for future in as_completed(futures):
                q,pp,rr,tt=future.result()
                players.extend(pp);rosters.extend(rr);totals.extend(tt)
                audit.append(q);print(q['team'],q['stats_status'],q['stat_players'],q['roster_status'],q['stats_error'][:160],flush=True)
                # Checkpoint after every team so interrupted jobs still have partial data.
                write_csv(a.out/'d2_data_quality.csv',audit);write_csv(a.out/'d2_player_season_stats.csv',players);write_csv(a.out/'d2_rosters.csv',rosters);write_csv(a.out/'d2_team_totals.csv',totals)
    print(json.dumps({'attempted':len(audit),'validated':sum(q['stats_status']=='validated' for q in audit),'reported_players':sum(p['stats_status']=='reported' for p in players)}),flush=True)
if __name__=='__main__':main()
