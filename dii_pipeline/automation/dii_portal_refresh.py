#!/usr/bin/env python3
"""Isolated DII website factual feed. Existing scraper and DI systems untouched."""
import argparse,csv,json,math,re,unicodedata,datetime,concurrent.futures,os,io
from pathlib import Path
from urllib.parse import urljoin,urlparse,parse_qs
import requests
from bs4 import BeautifulSoup
SOURCE='https://masseyratings.com/cb/ncaa-d2/ratings'
ID=re.compile(r'^dii:\d+:(?:\d+|[a-z0-9]+:\d{2})$')
FIELDS={'gp':'gp','gs':'gs','minutes_pg':'mpg','pts_pg':'ppg','reb_pg':'rpg','ast_pg':'apg','stl_pg':'spg','blk_pg':'bpg','tov_pg':'tpg','fg2m':'twoPM','fg2a':'twoPA','fg3m':'threePM','fg3a':'threePA','ftm':'ftm','fta':'fta','fg2_pct':'twoPct','fg3_pct':'threePct','ft_pct':'ftPct','efg_pct':'efgPct','ts_pct_est':'tsPct'}
def csvrows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def norm(s):
    return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',str(s or '')).encode('ascii','ignore').decode().lower())
def num(x):
    try:
        n=float(x);return round(n,4) if math.isfinite(n) else None
    except (ValueError,TypeError):return None
def image(u):
    u=str(u or '').strip()
    p=urlparse(u)
    return u if len(u)<1000 and p.scheme=='https' and p.hostname and not p.username and not p.password and not re.search(r'placeholder|default[-_]?headshot|no[-_]?photo|no[-_]?image|silhouette|spacer|blank\.',u,re.I) else None
def valid(r):
    if r.get('stats_status')!='reported':return False
    v=[num(r.get(k)) for k in 'gp minutes fgm fga fg3m fg3a ftm fta pts reb ast'.split()]
    if any(x is None or x<0 for x in v):return False
    g,m,f,a,t,b,ft,fa,p,reb,ast=v
    return g>0 and 0<=m/g<=45 and f<=a and t<=b and t<=f and b<=a and f-t<=a-b and ft<=fa and abs(p-(2*f+t+ft))<.01
def players(rows):
    out=[];seen=set()
    for r in rows:
        key='dii:'+r['player_key']
        if not ID.fullmatch(key) or key in seen or r['season']!='2026-27' or not r['name'] or not key.startswith('dii:'+r['team_id']+':'):raise ValueError('invalid or duplicate source identity')
        seen.add(key);ok=valid(r)
        p={'id':key,'name':r['name'],'school':r['team'],'conference':r.get('conference') or '', 'heightIn':num(r.get('height_in')),'weightLb':num(r.get('weight_lb')),'position':r.get('position') or '', 'class':r.get('class') or '', 'headshot':image(r.get('headshot_url')),'fetchedAt':r.get('fetched_at') or None,'status':'reported' if ok else ('invalid_stats' if r.get('stats_status')=='reported' else 'not_reported'),'sample':('limited' if num(r['minutes'])<120 else 'reported') if ok else 'unavailable'}
        p.update({d:num(r.get(k)) if ok else None for k,d in FIELDS.items()})
        if p['gs'] is not None and not 0<=p['gs']<=p['gp']:p['gs']=None
        for k in ('twoPct','threePct','ftPct','efgPct','tsPct'):
            if p[k] is not None and not 0<=p[k]<=1.5:p[k]=None
        out.append(p)
    if len(out)<4500 or sum(x['status']=='reported' for x in out)<3800 or len({x['id'].split(':')[1] for x in out})<275:raise ValueError('national coverage guard')
    return out
def text(t):return t.get_text(' ',strip=True)
def parse_massey(html):
    s=BeautifulSoup(html,'html.parser')
    m=re.search(r'Using games thru\s+(?:\w{3},?\s+)?([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})',text(s),re.I)
    if not m:raise ValueError('no Massey games-through date')
    ds=m[1];date=None
    for fmt in ('%b %d, %Y','%B %d, %Y'):
        try:date=datetime.datetime.strptime(ds,fmt).date().isoformat();break
        except ValueError:pass
    if not date:raise ValueError('bad Massey date')
    out=[]
    for table in s.find_all('table'):
        for header in table.find_all('tr'):
            cells=header.find_all(['th','td'],recursive=False)
            labels=[text(c).lower() for c in cells]
            if not all(k in labels for k in ('team','rat','pwr','sos')):continue
            expanded=[lab for lab,c in zip(labels,cells) for _ in range(int(c.get('colspan',1)))]
            for tr in table.find_all('tr'):
                td=tr.find_all('td',recursive=False)
                if not td:continue
                # Some versions put rank/value in one cell; others use colspan=2.
                cols=expanded if len(td)==len(expanded) else labels if len(td)==len(labels) else None
                if cols is None:continue
                def vals(label):
                    return re.findall(r'[-+]?\d+(?:\.\d+)?',' '.join(text(c) for c,k in zip(td,cols) if k==label))
                a=td[cols.index('team')].find('a',href=True)
                if not a:continue
                name=text(a);href=a['href'];mid=parse_qs(urlparse(href).query).get('t',[None])[0]
                if not mid:
                    hit=re.search(r'/team/(\d+)(?:/|$)',urlparse(href).path);mid=hit[1] if hit else None
                rat,pwr,sos=vals('rat'),vals('pwr'),vals('sos')
                if not (name and len(rat)>=2 and len(pwr)>=2 and len(sos)>=2):continue
                rank=int(rat[0])
                if 1<=rank<=400:out.append({'massey_id':mid,'massey_name':name,'rank':rank,'power':float(pwr[-1]),'sos':float(sos[-1])})
            if out:return date,out
    raise ValueError('Massey ratings table contract not recognized')
def refresh_massey(cross,previous):
    byid={str(x['massey_id']):x for x in cross};byn={norm(x['massey_name']):x for x in cross}
    result={};ranks=set();date=None
    for i in range(8):
        # First use the public HTML. If it is a JS shell, render normally in a
        # browser; if the site denies access, stop rather than defeat the restriction.
        url=SOURCE+('?page='+str(i) if i else '')
        r=requests.get(url,timeout=20,headers={'User-Agent':'Mozilla/5.0 (compatible; KStateBasketballResearch/1.0)'})
        r.raise_for_status()
        try:d,rs=parse_massey(r.text)
        except ValueError:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True)
                page=browser.new_page()
                try:
                    response=page.goto(url,wait_until='domcontentloaded',timeout=30000)
                    if response and response.status>=400:raise ValueError('Massey denied browser request')
                    page.wait_for_function("document.body.innerText.includes('Using games thru')",timeout=20000)
                    d,rs=parse_massey(page.content())
                finally:browser.close()
        if date and d!=date:raise ValueError('mixed Massey dates')
        date=d
        for row in rs:
            c=byid.get(str(row['massey_id'])) if row['massey_id'] else byn.get(norm(row['massey_name']))
            if not c:continue
            if norm(row['massey_name'])!=norm(c['massey_name']):raise ValueError('Massey identity/name conflict')
            tid=str(c['team_id']);entry={k:row[k] for k in ('rank','power','sos')}
            if tid in result and result[tid]!=entry:raise ValueError('Massey conflicting team')
            result[tid]=entry
        if len(result)==len(cross):break
    if not date or date<previous or date>datetime.datetime.now(datetime.timezone.utc).date().isoformat():raise ValueError('Massey date regressed or future')
    if len(result)!=len(cross) or len({r['rank'] for r in result.values()})!=len(result):raise ValueError('Massey coverage/unique ranks guard')
    return date,result
def parse_authorized_ratings(raw,cross,previous,today=None):
    """Normalized provider-authorized CSV, joined on reviewed Massey identities.
    A full coherent snapshot is mandatory; never advance date on partial data."""
    today=today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    expected={str(c['massey_id']):c for c in cross}
    rows=list(csv.DictReader(io.StringIO(raw.lstrip('\ufeff'))))
    if not rows or len(rows)>500:raise ValueError('rating row count')
    result={};seen=set();dates=set();ranks=set()
    for row in rows:
        mid=str(row.get('massey_id') or '').strip()
        if not mid or mid in seen:raise ValueError('duplicate or missing Massey identity')
        seen.add(mid)
        if mid not in expected:continue
        c=expected[mid]
        if row.get('season')!='2026-27' or norm(row.get('massey_name'))!=norm(c['massey_name']):raise ValueError('rating season or identity conflict')
        d=row.get('as_of','')
        if datetime.date.fromisoformat(d).isoformat()!=d or d<previous or d>today:raise ValueError('rating date out of range')
        dates.add(d)
        rank=int(row['rank'])
        power=float(row['massey_power']);sos=float(row['massey_sos'])
        if not 1<=rank<=400 or rank in ranks or not all(math.isfinite(x) and abs(x)<=1000 for x in (power,sos)):raise ValueError('rating values')
        ranks.add(rank)
        result[str(c['team_id'])]={'rank':rank,'power':power,'sos':sos}
    if len(result)!=len(expected) or len(dates)!=1:raise ValueError('incomplete or mixed-date rating export')
    return dates.pop(),result
def authorized_ratings(cross,previous):
    # URL is configured only after the provider authorizes recurring access.
    # Do not log URL, tokens, or response body.
    url=os.environ.get('MASSEY_DII_CSV_URL','').strip()
    if not url:raise ValueError('authorized Massey CSV not configured')
    p=urlparse(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password:raise ValueError('HTTPS ratings URL required')
    with requests.get(url,timeout=(8,20),stream=True,allow_redirects=False,headers={'Accept':'text/csv'}) as r:
        if r.status_code!=200:raise ValueError('authorized ratings source unavailable')
        body=bytearray()
        for chunk in r.iter_content(8192):
            body.extend(chunk)
            if len(body)>500000:raise ValueError('oversize rating export')
    return parse_authorized_ratings(body.decode('utf-8-sig'),cross,previous)
def school_keys(value):
    # Remove only institutional designators, keep state/location qualifiers.
    v=str(value or '').lower()
    return {norm(v)}
def ncaa_logo_candidates(directory,cross):
    # NCAA's full school index, not the first paginated HTML screen.
    # Match long names first, then exact unique published aliases. Never fuzzy-match.
    def keys(value):
        v=str(value or '').lower().replace('&',' and ')
        v=re.sub(r'\b(university|college|of|the)\b',' ',v)
        return norm(v)
    official={}
    for endpoint in ('https://www.ncaa.com/json/schools','https://ncaa-api.henrygd.me/schools-index'):
        try:
            r=requests.get(endpoint,timeout=25,headers={'User-Agent':'Mozilla/5.0'});r.raise_for_status()
            data=r.json()
            if not isinstance(data,list) or len(data)<500:continue
            for x in data:
                slug=x.get('slug')
                if not isinstance(slug,str) or not re.fullmatch(r'[a-z0-9-]+',slug):continue
                official[slug]={k for k in (x.get('name'),x.get('long_name'),x.get('long')) if isinstance(k,str) and k.strip()}
            if len(official)>=500:break
        except (requests.RequestException,ValueError,TypeError) as exc:print('School index unavailable:',type(exc).__name__)
    print('Full NCAA directory entries:',len(official))
    exact={};short={}
    for slug,names in official.items():
        for name in names:
            exact.setdefault(norm(name),set()).add(slug)
            # Only retain substantial institutional-name variants; no Georgia College -> Georgia.
            k=keys(name)
            if len(k)>=7:short.setdefault(k,set()).add(slug)
    crossby={str(c['team_id']):c for c in cross}
    reviewed_aliases=json.loads("{\"10\":[\"Alabama Huntsville\",\"Alabama-Huntsville\",\"Ala. Huntsville\",\"UAH\",\"University of Alabama in Huntsville\"],\"13\":[\"Albany State (GA)\",\"Albany State (Ga.)\",\"Albany State (Georgia)\",\"Albany St. (Ga.)\",\"Albany State University\"],\"91\":[\"Cal Poly Pomona\",\"California Poly Pomona\",\"Cal Poly-Pomona\"],\"92\":[\"Cal State Dominguez Hills\",\"Cal St. Dominguez Hills\",\"CSU Dominguez Hills\"],\"93\":[\"Cal State San Bernardino\",\"Cal St. San Bernardino\",\"CSUSB\",\"CSU San Bernardino\"],\"98\":[\"Cal State East Bay\",\"Cal St. East Bay\",\"CSU East Bay\",\"Cal St East Bay\"],\"100\":[\"Cal State LA\",\"Cal St. Los Angeles\",\"Cal State Los Angeles\",\"Cal State L.A.\",\"CSU Los Angeles\"],\"103\":[\"Stanislaus State\",\"Cal State Stanislaus\",\"Cal St. Stanislaus\",\"Stanislaus St.\"],\"197\":[\"East Stroudsburg\",\"East Stroudsburg University\"],\"205\":[\"Montana State Billings\",\"Mont. St. Billings\",\"Montana St. Billings\",\"MSU Billings\"],\"435\":[\"Missouri S&T\",\"Missouri S & T\",\"Mo. S&T\",\"Missouri Science and Technology\"],\"537\":[\"UNC Pembroke\",\"North Carolina Pembroke\",\"UNC-Pembroke\",\"N.C. Pembroke\"],\"658\":[\"Southern Connecticut State\",\"Southern Conn. St.\",\"Southern Connecticut St.\",\"Southern Connecticut\"],\"1097\":[\"Georgia Southwestern\",\"Georgia Southwestern State\",\"Ga. Southwestern\",\"Georgia Southwestern St.\"],\"1156\":[\"Nebraska Kearney\",\"Nebraska-Kearney\",\"Neb.-Kearney\",\"Nebraska at Kearney\"],\"1240\":[\"Minnesota State Moorhead\",\"Minn. St. Moorhead\",\"MSU Moorhead\",\"Minnesota St. Moorhead\"],\"1371\":[\"Southeastern Oklahoma State\",\"Southeastern Okla. St.\",\"Southeastern Oklahoma St.\",\"SE Oklahoma State\"],\"8736\":[\"Southwest Minnesota State\",\"Southwest Minn. St.\",\"Southwest Minnesota St.\",\"SW Minnesota State\"],\"8744\":[\"Southwestern Oklahoma State\",\"Southwestern Okla. St.\",\"Southwestern Oklahoma St.\",\"SW Oklahoma State\"],\"9012\":[\"Missouri Southern\",\"Missouri Southern State\",\"Missouri Southern St.\",\"Mo. Southern St.\"],\"9013\":[\"Missouri Western\",\"Missouri Western State\",\"Missouri Western St.\",\"Mo. Western St.\"],\"9680\":[\"Embry-Riddle (FL)\",\"Embry-Riddle (Fla.)\",\"Embry-Riddle Florida\",\"Embry-Riddle Aeronautical University (FL)\",\"Embry-Riddle Aeronautical University (Fla.)\"],\"9754\":[\"Colorado Springs\",\"UC Colorado Springs\",\"UCCS\",\"University of Colorado at Colorado Springs\",\"Colorado-Colorado Springs\"],\"12799\":[\"Wheeling\",\"Wheeling Jesuit\",\"Wheeling Jesuit University\"],\"19117\":[\"Salem (WV)\",\"Salem (W.Va.)\",\"Salem International\",\"Salem International University\",\"Salem University (WV)\",\"Salem University (W.Va.)\"],\"30055\":[\"Cal State Monterey Bay\",\"Cal St. Monterey Bay\",\"CSU Monterey Bay\"],\"30093\":[\"Auburn Montgomery\",\"Auburn-Montgomery\",\"AUM\",\"Auburn University Montgomery\"],\"30139\":[\"South Dakota Mines\",\"South Dakota School of Mines\",\"SD Mines\",\"S.D. Mines\",\"South Dakota Mines & Technology\"],\"30153\":[\"Union (TN)\",\"Union (Tenn.)\",\"Union University (Tennessee)\",\"Union University (TN)\",\"Union TN\",\"Union (Tennessee)\"],\"30178\":[\"Northwestern Oklahoma State\",\"Northwestern Okla. St.\",\"Northwestern Oklahoma St.\",\"NW Oklahoma State\"],\"30198\":[\"Cal State San Marcos\",\"Cal St. San Marcos\",\"CSU San Marcos\"],\"30263\":[\"Vanguard\",\"Vanguard University of Southern California\"],\"30284\":[\"Shawnee State\",\"Shawnee St.\"]}")
    # These seven identities were reviewed against the official directory labels
    # in run 48575391398. Require the expected label at the pinned slug every run.
    reviewed_slugs={
        '435':('missouri-snt','Missouri S&T'),
        '1371':('southeastern-okla','Southeastern Oklahoma State Univ.'),
        '8744':('southwestern-okla','Southwestern Oklahoma State Univ.'),
        '9680':('embry-riddle-fl','Embry-Riddle University'),
        '9754':('uc-colo-springs','Univ. of Colorado-Colorado Springs'),
        '19117':('salem-intl','Salem University'),
        '30178':('northwestern-okla','Northwestern Oklahoma State Univ.')
    }
    proposed={}
    for t in directory:
        tid=str(t['team_id']);c=crossby.get(tid)
        if not c:continue
        if tid in reviewed_slugs:
            slug,label=reviewed_slugs[tid]
            if norm(label) in {norm(x) for x in official.get(slug,set())}:proposed[tid]=slug
            continue
        names=(t['team'],c['massey_name'])
        found=exact.get(norm(names[0]),set())
        if not found:
            found=exact.get(norm(names[1]),set())
        if not found:
            k=keys(names[0])
            found=short.get(k,set()) if len(k)>=7 else set()
        if not found:
            found=set().union(*(exact.get(norm(x),set()) for x in reviewed_aliases.get(tid,[])))
        if len(found)!=1:
            if tid in reviewed_aliases:
                import difflib
                queries=[norm(x) for x in (t['team'],c['massey_name'],*reviewed_aliases[tid])]
                matches=sorted(((max(difflib.SequenceMatcher(None,q,norm(n)).ratio() for q in queries for n in ns),sl,sorted(ns)) for sl,ns in official.items() if ns),reverse=True)[:3]
                print('UNRESOLVED LOGO',tid,t['team'],matches)
            continue
        slug=next(iter(found))
        if tid=='1096' and slug=='georgia':continue
        proposed[tid]=slug
    counts={}
    for slug in proposed.values():counts[slug]=counts.get(slug,0)+1
    return {tid:'https://www.ncaa.com/sites/default/files/images/logos/schools/bgl/'+slug+'.svg' for tid,slug in proposed.items() if counts[slug]==1}
def check_logo(u):
    if not image(u):return None
    try:
        with requests.get(u,timeout=8,stream=True) as q:
            if q.ok and q.headers.get('Content-Type','').lower().startswith('image/'):return u
    except requests.RequestException:pass
    return None
def logo(team,candidate=None):
    # Exact logo asset links observed on the two official athletic homepages.
    reviewed_media={'30263':('https://vanguardlions.com/images/logos/site/site.png?width=48','Vanguard University'),
                    '30284':('https://dxbhsrqyrr690.cloudfront.net/sidearm.nextgen.sites/shawneestateohio.sidearmsports.com/images/responsive_2025/SSU_BEAR_HEAD_FC.svg','Shawnee State University')}
    row=reviewed_media.get(str(team.get('team_id')))
    if row and norm(team.get('team'))==norm(row[1]):
        checked=check_logo(row[0])
        if checked:return checked
    if str(team.get('team_id'))=='1096' and str(candidate or '').endswith('/georgia.svg'):candidate=None
    official=check_logo(candidate) if candidate else None
    if official:return official
    # Only official athletics homepage logo markup; never guess ESPN/NCAA IDs.
    url=team.get('athletics_url','')
    if not url.startswith('https://'):return None
    try:
        r=requests.get(url,timeout=9,headers={'User-Agent':'Mozilla/5.0'});r.raise_for_status()
        s=BeautifulSoup(r.text,'html.parser')
        sels=['header a.sidearm-logo img','header .sidearm-logo img','header a[class*="site-logo"] img','header img[class*="site-logo"]','header .header-logo img','header .site-logo img','header a[href="/"] img[alt*="logo" i]','header [data-test-id*="logo"] img']
        for sel in sels:
            for im in s.select(sel):
                alt=im.get('alt','');raw=im.get('data-src') or im.get('src') or ''
                if re.search(r'sponsor|conference|ncaa|adidas|nike|ticket|social',alt+' '+raw,re.I):continue
                u=image(urljoin(r.url,raw))
                if not u:continue
                with requests.get(u,timeout=8,stream=True) as q:
                    if q.ok and q.headers.get('Content-Type','').lower().startswith('image/'):return u
    except (requests.RequestException,ValueError):pass
    return None
def build(source,crosspath,out):
    rows=csvrows(source/'d2_player_season_stats.csv');directory=csvrows(source/'d2_teams.csv');cross=csvrows(crosspath)
    if len(cross)!=280 or len({r['team_id'] for r in cross})!=280 or len({r['massey_id'] for r in cross})!=280:raise ValueError('reviewed crosswalk coverage')
    old=json.loads(out.read_text()) if out.exists() else {}
    ps=players(rows);oldteams={t['id']:t for t in old.get('teams',[])}
    date=old.get('masseyAsOf') or max(c['as_of'] for c in cross)
    ratings={c['team_id']:{'rank':int(c['rank']),'power':float(c['massey_power']),'sos':float(c['massey_sos'])} for c in cross}
    if oldteams:
        prior={t['id'].split(':')[1]:{k:t.get(k) for k in ('rank','power','sos')} for t in oldteams.values() if t.get('rank') is not None}
        if set(prior)==set(ratings):ratings=prior
    status='updated'
    try:date,ratings=authorized_ratings(cross,date)
    except Exception as exc:
        status='retained';print('Massey retained: authorized export missing, unavailable, stale or invalid.',type(exc).__name__)
    covered={p['id'].split(':')[1] for p in ps};dirby={str(t['team_id']):t for t in directory}
    if not covered<=set(dirby):raise ValueError('unrecognized school identity')
    teams=[]
    for tid in sorted(covered,key=int):
        t=dirby[tid];key='dii:'+tid
        teams.append({'id':key,'name':t['team'],'conference':t.get('conference') or '',**ratings.get(tid,{'rank':None,'power':None,'sos':None}),'logo':oldteams.get(key,{}).get('logo')})
    # Correct an ambiguous first-pass directory match: Georgia College is not UGA.
    for t in teams:
        if t['id']=='dii:1096' and str(t.get('logo') or '').endswith('/georgia.svg'):t['logo']=None
    missing=[t for t in teams if not t['logo']]
    ncaa_candidates=ncaa_logo_candidates(directory,cross) if missing else {}
    print('Exact NCAA school slug candidates:',len(ncaa_candidates))
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        for t,u in zip(missing,pool.map(logo,[dirby[t['id'].split(':')[1]] for t in missing],[ncaa_candidates.get(t['id'].split(':')[1]) for t in missing])):
            if u:t['logo']=u
    teams.sort(key=lambda t:(t['rank'] is None,t['rank'] or 999,t['name']))
    feed={'schemaVersion':1,'division':'DII','season':'2026-27','sourceFetchedThrough':max(p['fetchedAt'] or '' for p in ps),'generatedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'masseyAsOf':date,'masseyStatus':status,'players':ps,'teams':teams}
    if old and feed['sourceFetchedThrough']<old.get('sourceFetchedThrough',''):raise ValueError('source date regressed')
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_suffix('.tmp');temp.write_text(json.dumps(feed,separators=(',',':'),allow_nan=False));temp.replace(out)
    print(json.dumps({'players':len(ps),'teams':len(teams),'reported':sum(p['status']=='reported' for p in ps),'headshotURLs':sum(bool(p['headshot']) for p in ps),'logoURLs':sum(bool(t['logo']) for t in teams),'masseyAsOf':date,'masseyStatus':status,'sourceFetchedThrough':feed['sourceFetchedThrough'],'bytes':out.stat().st_size}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--crosswalk',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.source,a.crosswalk,a.out)
