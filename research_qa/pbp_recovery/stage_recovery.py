"""Stage only validated monotonic recovery; never pushes or changes a source feed outside checkout."""
import collections,hashlib,json,pathlib,re,shutil,subprocess,sys
import morning_report as m
p=m.p
ROOT=pathlib.Path('.')
DATA=ROOT/'data'
CACHE=DATA/'advanced_2027_verified_games'
ARCHIVE=DATA/'advanced_2027_pbp/games'
PUBLIC=ROOT/'public'
KINDS={'shots':'shots','onoff':'onoff','positions':'positions'}
ID=re.compile(r'^[0-9]{8,11}$')
def read(f):return json.loads(f.read_text())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def sha():return subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
def old_cache(gid):
    f=CACHE/(gid+'.json')
    return read(f) if f.exists() else {}
def candidate(gid,events,box,roster,old):
    """Never replace a verified component. Require consistency with existing shot evidence."""
    check(ID.fullmatch(gid),'Invalid game ID')
    if old.get('lineup') is not None:return None
    if len(events)<50:return None
    shots,sr=p.shot_game(gid,events,box)
    if shots is None:return None
    # A different shot record would make raw PBP and a preserved shot component inconsistent.
    if old.get('shots') is not None and shots!=old['shots']:return None
    lineup,lr=p.lineup_game(gid,events,box,shots,roster)
    if old.get('shots') is not None and lineup is None:return None
    return dict(schemaVersion=1,season=2027,gameId=gid,shots=shots,lineup=lineup,
                qa=dict(shotsVerified=True,lineupVerified=lineup is not None))
def load_shards(kind):
    stem=KINDS[kind];folder=PUBLIC/('portal_'+kind+'_2027')
    out={}
    for i in range(128):
        shard=read(folder/(stem+'_'+str(i).zfill(3)+'.json'))
        check(shard['season']==2027 and shard['shard']==i and shard['modulo']==128,'Invalid shard '+kind)
        for pid,v in shard['players'].items():
            check(pid.isdigit() and int(pid)%128==i and pid not in out,'Invalid player shard')
            out[pid]=v
    return read(folder/'manifest.json'),out
def row_multiset(rows):return collections.Counter(tuple(r) for r in rows)
def check_shards(before,after,expected,old):
    shots_add=sum(old[g].get('shots') is None for g in expected)
    line_add=sum(old[g].get('lineup') is None and v['lineup'] is not None for g,v in expected.items())
    affected_shots={pid for g,v in expected.items() if old[g].get('shots') is None for pid in v['shots']}
    affected_line={pid for g,v in expected.items() if v['lineup'] is not None for pid in v['lineup']}
    additions=collections.defaultdict(collections.Counter)
    for g,v in expected.items():
        if old[g].get('shots') is None:
            for pid,rs in v['shots'].items():additions[pid].update(row_multiset(rs))
    for kind in KINDS:
        bm,b=before[kind];am,a=after[kind]
        check(am['gamesVerified']==bm['gamesVerified']+(shots_add if kind=='shots' else line_add),'Unexpected verified count '+kind)
        check(set(b)<=set(a),'Lost player coverage '+kind)
        affected=affected_shots if kind=='shots' else affected_line
        check(set(a)-set(b)<=affected,'Unexpected new players '+kind)
        for pid in b:
            if pid not in affected:check(a[pid]==b[pid],'Unrelated player changed '+kind+':'+pid)
        if kind=='shots':
            for pid in affected:
                check(row_multiset(a[pid])==row_multiset(b.get(pid,[]))+additions[pid],'Shot rows do not reconcile '+pid)
        elif kind=='onoff':
            for pid in affected:
                gains=[v['lineup'][pid] for v in expected.values() if v['lineup'] and pid in v['lineup']]
                oldrow=b.get(pid,{})
                check(a[pid]['games']==oldrow.get('games',0)+len(gains),'On/off game count mismatch '+pid)
                check(abs(a[pid]['verifiedBoxMinutes']-oldrow.get('verifiedBoxMinutes',0)-sum(r['boxMinutes'] for r in gains))<.01,'On/off minutes mismatch '+pid)
    return dict(shots=shots_add,lineups=line_add,players_shots=len(affected_shots),players_lineups=len(affected_line))
def stage(d):
    report=read(d/'report.json')
    check(report['source_revision']==sha() and report['report_only'] is True and report['controls_passed'] is True,'Audit source/control mismatch')
    check(sum(s['errors'] for s in report['summary'].values())==0,'Retrieval errors: do not publish')
    check(subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],text=True).strip()=='','Source checkout not clean')
    boxes,roster,_=m.snapshot()
    expected={};old={};blocked=[]
    for r in report['results']:
        if not (r.get('recover_shots') or r.get('recover_lineup')):continue
        gid=r['id'];check(ID.fullmatch(gid) and gid in boxes and gid not in old,'Invalid/duplicate candidate')
        old[gid]=old_cache(gid)
        events=p.read_csv(d/(gid+'.csv.gz'))
        check(all(str(x.get('game_id'))==gid for x in events),'Wrong game identity')
        item=candidate(gid,events,boxes[gid],roster,old[gid])
        if item is None:
            blocked.append(gid);continue
        expected[gid]=item
    result=dict(source_revision=sha(),games=list(expected),blocked=blocked)
    if not expected:
        result.update(shots=0,lineups=0,players_shots=0,players_lineups=0)
        p.save_json(d/'staged.json',result);print(json.dumps(result));return
    before={k:load_shards(k) for k in KINDS}
    cache_hash={f.name:digest(f) for f in CACHE.glob('*.json')}
    # Raw input and per-game caches are only changed in this isolated checkout.
    for gid in expected:shutil.copyfile(d/(gid+'.csv.gz'),ARCHIVE/(gid+'.csv.gz'))
    p.publish(ROOT)
    after_hash={f.name:digest(f) for f in CACHE.glob('*.json')}
    changed={f for f in set(cache_hash)|set(after_hash) if cache_hash.get(f)!=after_hash.get(f)}
    check(changed=={g+'.json' for g in expected},'Unrelated verified cache changed: '+str(changed))
    for gid,v in expected.items():
        check(old_cache(gid)==v,'Production publisher result differs from candidate '+gid)
        for component in ('shots','lineup'):
            if old[gid].get(component) is not None:check(old_cache(gid)[component]==old[gid][component],'Verified data replaced')
    after={k:load_shards(k) for k in KINDS}
    result.update(check_shards(before,after,expected,old))
    p.save_json(d/'staged.json',result);print('RECOVERY_STAGE',json.dumps(result),flush=True)
def allowlist(d):
    result=read(d/'staged.json')
    check(result['source_revision']==sha(),'Wrong source revision')
    allowed=set()
    for gid in result['games']:
        check(ID.fullmatch(gid),'Invalid staged ID')
        allowed.update({f'data/advanced_2027_pbp/games/{gid}.csv.gz',f'data/advanced_2027_verified_games/{gid}.json'})
    allowed.add('public/player_table_inputs_2027.json')
    for kind,stem in KINDS.items():
        allowed.add(f'public/portal_{kind}_2027/manifest.json')
        allowed.update(f'public/portal_{kind}_2027/{stem}_{i:03}.json' for i in range(128))
    return allowed
def patch(d):
    result=read(d/'staged.json')
    check(result['games'],'No staged recoveries')
    compact=read(PUBLIC/'player_table_inputs_2027.json')
    factual=read(PUBLIC/'portal_factual_data.json')
    check(compact['factualGeneratedAt']==factual['generatedAt'] and compact['count']>=4000,'Compact source mismatch')
    # Validate all compact shot counts against rebuilt public shot rows, including recovered players.
    manifest,shots=load_shards('shots')
    checked=0
    for key,v in compact['players'].items():
        pid=key.split(':')[0];r=shots.get(pid)
        if not r:continue
        groups=[[s for s in r if s[8]==zone] for zone in ('Rim','Short Paint','Midrange')]
        want=[len(r),*[n for g in groups for n in (len(g),sum(s[4] for s in g))]]
        check(v[4] is not None and v[4][:7]==want,'Compact shots mismatch '+key);checked+=1
    check(checked>=.9*manifest['playersWithShots'],'Compact coverage loss')
    subprocess.run(['git','add','--sparse','--',*sorted(allowlist(d))],check=True)
    verify_patch(d)
    with (d/'recovery.patch').open('wb') as f:subprocess.run(['git','diff','--cached','--binary','--full-index','HEAD'],stdout=f,check=True)
    print('COMPACT_VERIFIED',checked,'PATCH_BYTES',(d/'recovery.patch').stat().st_size,flush=True)
def verify_patch(d):
    allowed=allowlist(d)
    raw=subprocess.check_output(['git','diff','--cached','--name-status','--no-renames','-z','HEAD']).decode().split('\0')
    check(raw[-1]=='','Invalid diff')
    changed={}
    for i in range(0,len(raw)-1,2):
        status,path=raw[i:i+2]
        check(status in ('A','M') and path in allowed,'Disallowed patch change '+status+' '+path)
        changed[path]=status
    check('public/player_table_inputs_2027.json' in changed,'Missing compact feed')
    for gid in read(d/'staged.json')['games']:
        for path in (f'data/advanced_2027_pbp/games/{gid}.csv.gz',f'data/advanced_2027_verified_games/{gid}.json'):
            check(path in changed,'Missing candidate '+path)
    subprocess.run(['git','diff','--cached','--check'],check=True)
    check(subprocess.run(['git','diff','--quiet'],check=False).returncode==0,'Unstaged changes')
    print('ALLOWLIST_PASS',len(changed),'files',flush=True)
if __name__=='__main__':
    {'stage':stage,'patch':patch,'verify':verify_patch}[sys.argv[1]](pathlib.Path(sys.argv[2]))
