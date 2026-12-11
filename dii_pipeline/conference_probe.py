"""Probe independent official conference pages. Partial fields never promoted to validated stats."""
import argparse,re,json,time
from datetime import datetime,timezone
from urllib.parse import urlparse
from pathlib import Path
from bs4 import BeautifulSoup
from scrape_d2 import Client,txt,number,norm,write_csv
SOURCES=[
('224','Ferris State','https://gliac.org/teamstats.aspx?path=mbball&year=2026&school=fsu'),
('1000','Carson-Newman','https://thesac.com/teamstats.aspx?path=mbball&year=2026&school=cn'),
('1023','Coker','https://thesac.com/teamstats.aspx?path=mbball&year=2026&school=cok'),
('1199','Mars Hill','https://thesac.com/teamstats.aspx?path=mbball&year=2026&school=mhu'),
('12830','Tusculum','https://thesac.com/teamstats.aspx?path=mbball&year=2026&school=tu'),
('216','Emory & Henry','https://thesac.com/teamstats.aspx?path=mbball&year=2026&school=eh'),
('74','Bridgeport','https://caccathletics.org/teamstats.aspx?path=mbball&year=2026&school=bridgeport'),
('186','District of Columbia','https://eccsports.org/teamstats.aspx?path=mbball&year=2026&school=districtofcolumbia'),
('1348','St. Thomas Aquinas','https://eccsports.org/teamstats.aspx?path=mbball&year=2026&school=st.thomasaquinas'),
('689','Tampa','https://sunshinestateconference.com/teamstats.aspx?path=mbball&year=2026&school=tampa'),
('8956','Dominican','https://caccathletics.org/teamstats.aspx?path=mbball&year=2026&school=dominican'),
('1460','Wilmington','https://caccathletics.org/teamstats.aspx?path=mbball&year=2026&school=wilmington'),
('510','Northwood','https://greatmidwestsports.com/teamstats.aspx?path=mbball&year=2026&school=nu'),
('30051','King','https://conferencecarolinas.com/teamstats.aspx?path=mbball&year=2026&school=king'),
('30151','Shorter','https://conferencecarolinas.com/teamstats.aspx?path=mbball&year=2026&school=shorter'),
('100','Cal State LA','https://goccaa.org/teamstats.aspx?path=mbball&year=2026&school=csula'),
('237','Fort Valley State','https://thesiac.com/teamstats.aspx?path=mbball&year=2026&school=fvsu'),
('30244','Edward Waters','https://thesiac.com/teamstats.aspx?path=mbball&year=2026&school=ewu'),
('423','Millersville','https://psacsports.org/teamstats.aspx?path=mbball&year=2026&school=ville'),
]
HEAD=['Player','GP','MP','PTS','PPG','FGM','FGA','FG%','3PM','3PA','3P%','FTM','FTA','FT%','OREB','DREB','REB/G','AST','AST/G','STL','BLK']
MAP={1:'gp',2:'minutes',3:'pts',5:'fgm',6:'fga',8:'fg3m',9:'fg3a',11:'ftm',12:'fta',14:'oreb',15:'dreb',17:'ast',19:'stl',20:'blk'}
def parse(html,school):
    soup=BeautifulSoup(html,'html.parser')
    title=' '.join(txt(t) for t in soup.select('title,h1,h2'))
    if norm(school) not in norm(title):raise ValueError('school identity not confirmed in page heading')
    tables=[]
    for t in soup.select('table'):
        if txt(t.caption).lower()!='player statistics':continue
        heads=t.select('thead tr')
        if heads and [txt(x) for x in heads[-1].find_all(['th','td'],recursive=False)]==HEAD:tables.append(t)
    if len(tables)!=1:raise ValueError('conference player schema missing or ambiguous')
    rows=[]
    for tr in tables[0].select('tbody tr'):
        v=[txt(x) for x in tr.find_all(['td','th'],recursive=False)]
        if len(v)!=len(HEAD):continue
        if not v[0] or v[0].lower()=='team':continue
        d={k:number(v[i]) for i,k in MAP.items()}
        if any(x is None or x<0 for x in d.values()):raise ValueError('missing required published counting stat')
        if 2*d['fgm']+d['fg3m']+d['ftm']!=d['pts']:raise ValueError('points arithmetic mismatch')
        rows.append(dict(name=v[0],**d,reb=d['oreb']+d['dreb'],stats_status='partial_unreconciled'))
    if not rows or len({norm(r['name']) for r in rows})!=len(rows):raise ValueError('empty or ambiguous player records')
    return rows
def render_public_page(browser,client,url):
    # Only use browser rendering after the ordinary HTTP client has checked
    # robots.txt and successfully fetched this exact public document.
    from playwright.sync_api import TimeoutError as BrowserTimeout
    domain=(urlparse(url).hostname or '').lower().removeprefix('www.')
    time.sleep(max(0,client.delays.get(domain,1.5)-(time.monotonic()-client.last.get(domain,0))))
    ctx=browser.new_context(user_agent=client.s.headers['User-Agent'])
    page=ctx.new_page()
    # No login, anti-bot evasion, proxy rotation or access-control bypass.
    def route(req):
        target=urlparse(req.request.url)
        if req.request.is_navigation_request() and target.hostname!=urlparse(url).hostname:
            req.abort()
        elif req.request.resource_type in ('image','media','font'):
            req.abort()
        else:req.continue_()
    page.route('**/*',route)
    try:
        client.last[domain]=time.monotonic()
        resp=page.goto(url,wait_until='domcontentloaded',timeout=25000)
        if not resp or resp.status!=200:raise ValueError('browser document not accessible')
        if urlparse(page.url).hostname!=urlparse(url).hostname:raise ValueError('browser changed host')
        page.wait_for_function("""() => [...document.querySelectorAll('table')].some(t => t.caption?.innerText.trim().toLowerCase()==='player statistics' && [...t.querySelectorAll('tbody tr')].some(r => r.cells.length===21 && r.cells[0].innerText.trim() && /^\\d+$/.test(r.cells[1].innerText.trim())))""",timeout=20000)
        return page.content()
    finally:ctx.close()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--browser',action='store_true');a=ap.parse_args()
    c=Client();c.s.headers['Accept-Encoding']='identity';rows=[];audit=[]
    manager=None;browser=None
    if a.browser:
        from playwright.sync_api import sync_playwright
        manager=sync_playwright().start();browser=manager.chromium.launch(headless=True)
    for tid,school,url in SOURCES:
        try:
            response=c.get(url);mode='http'
            try:p=parse(response.text,school)
            except ValueError as err:
                if browser is None or 'empty or ambiguous player records' not in str(err):raise
                p=parse(render_public_page(browser,c,response.url),school);mode='browser'
            rows.extend(dict(team_id=tid,team=school,source_url=url,fetched_at=datetime.now(timezone.utc).isoformat(),**r) for r in p)
            audit.append(dict(team_id=tid,team=school,url=url,status='partial',players=len(p),mode=mode,error=''))
        except Exception as e:audit.append(dict(team_id=tid,team=school,url=url,status='failed',players=0,error=str(e)))
        print(json.dumps(audit[-1]),flush=True)
        write_csv(a.out/'conference_probe_audit.csv',audit)
        write_csv(a.out/'conference_partial_players.csv',rows)
    if browser:browser.close()
    if manager:manager.stop()
    print(f'Conference probe: {sum(x["status"]=="partial" for x in audit)}/{len(audit)} accessible, {len(rows)} partial player records; no additions to validated coverage.')
if __name__=='__main__':main()
