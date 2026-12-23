"""Read-only selection and comparison for morning ESPN PBP audit."""
import collections,csv,datetime,decimal,json,os,pathlib,random,sys
from zoneinfo import ZoneInfo
sys.path.insert(0,'scripts')
import publish_2027_advanced as p

ROOT=pathlib.Path('data')
ARCHIVE=ROOT/'advanced_2027_pbp/games'
CACHE=ROOT/'advanced_2027_verified_games'
LIMIT=600
KEYS=('period_number','clock_display_value','type_text','text','team_id','athlete_id_1','athlete_id_2','score_value','coordinate_x','coordinate_y')
NUMERIC=set(KEYS)-{'clock_display_value','type_text','text'}

def select(rows, day, limit=LIMIT):
    """Prioritize up to 200 recent cases; rotate older backlog when above cap."""
    unresolved=sorted((r for r in rows if r['group']!='verified_control'),key=lambda r:(r['date'],r['id']),reverse=True)
    cutoff=(day-datetime.timedelta(days=7)).isoformat()
    recent=[r for r in unresolved if r['date']>=cutoff][:min(200,limit)]
    used={r['id'] for r in recent}
    rest=sorted((r for r in unresolved if r['id'] not in used),key=lambda r:(r['date'],r['id']))
    slots=limit-len(recent)
    if len(rest)>slots:
        start=(day.toordinal()*max(1,slots))%len(rest)
        rest=(rest[start:]+rest[:start])[:slots]
    controls=sorted((r for r in rows if r['group']=='verified_control'),key=lambda r:r['id'])
    controls=random.Random(day.toordinal()).sample(controls,min(8,len(controls)))
    return recent+rest+controls

def snapshot():
    boxes=p.load_box(ROOT/'advanced_2027_player_box.csv.gz')
    roster={str(r[0]):r for r in json.loads((ROOT/'roster_2027_advanced.json').read_text())['players']}
    dates={}
    for f in pathlib.Path('public/portal_game_logs_2027').glob('games_*.json'):
        for records in json.loads(f.read_text())['players'].values():
            for r in records:dates[str(r[1])]=r[2]
    return boxes,roster,dates

def prepare(d):
    boxes,_,dates=snapshot()
    day=datetime.datetime.now(ZoneInfo('America/Chicago')).date()
    rows=[]
    for gid in sorted(boxes):
        if gid not in dates or dates[gid]>=day.isoformat():continue
        saved=CACHE/(gid+'.json')
        v=json.loads(saved.read_text()) if saved.exists() else {}
        shot=v.get('shots') is not None
        lineup=v.get('lineup') is not None
        if lineup and not shot:raise ValueError('Invalid verified component state '+gid)
        archive=ARCHIVE/(gid+'.csv.gz')
        group='verified_control' if shot and lineup else 'lineup_rejected' if shot else 'shots_rejected' if archive.exists() else 'missing'
        rows.append(dict(id=gid,date=dates[gid],group=group,verified_shots=shot,verified_lineup=lineup))
    chosen=select(rows,day)
    if not chosen or not any(r['group']=='verified_control' for r in chosen):raise ValueError('No control population')
    d.mkdir(parents=True,exist_ok=True)
    with (d/'sample.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(chosen[0]));w.writeheader();w.writerows(chosen)
    meta=dict(source_revision=os.environ.get('GITHUB_SHA','local'),day=day.isoformat(),population=dict(collections.Counter(r['group'] for r in rows)),selected=dict(collections.Counter(r['group'] for r in chosen)))
    (d/'selection.json').write_text(json.dumps(meta))
    print(json.dumps(meta),flush=True)

def validate(gid,rows,box,roster):
    if len(rows)<50:return False,False,'missing_or_short','not_tested'
    try:
        shots,sr=p.shot_game(gid,rows,box)
        lineup,lr=p.lineup_game(gid,rows,box,shots,roster) if shots is not None else (None,'shot_unverified')
        return shots is not None,lineup is not None,sr,lr
    except Exception as e:return False,False,type(e).__name__,'exception'

def canon(k,v):
    v=str(v if v is not None else '').strip()
    if v.lower() in ('na','nan','none','null'):return ''
    if k in NUMERIC and v:
        try:return str(decimal.Decimal(v).normalize())
        except decimal.InvalidOperation:pass
    return v

def sig(row):return tuple(canon(k,row.get(k)) for k in KEYS)

def compare(r,a,b,box,roster):
    gid=r['id']
    old=validate(gid,a,box,roster);new=validate(gid,b,box,roster)
    ao,bo=list(map(sig,a)),list(map(sig,b))
    x,y=collections.Counter(ao),collections.Counter(bo)
    return dict(**r,oldRows=len(a),newRows=len(b),old=old,new=new,
                added=sum((y-x).values()),removed=sum((x-y).values()),sameOrdered=ao==bo,
                recover_shots=(r['verified_shots']=='False' and new[0]),
                recover_lineup=(r['verified_lineup']=='False' and new[1]))

def report(d):
    boxes,roster,_=snapshot()
    meta=json.loads((d/'selection.json').read_text())
    sample=list(csv.DictReader((d/'sample.csv').open()))
    rows=[]
    for r in sample:
        gid=r['id'];old=ARCHIVE/(gid+'.csv.gz');new=d/(gid+'.csv.gz')
        a=p.read_csv(old) if old.exists() else []
        if (d/(gid+'.error')).exists():
            rows.append(dict(**r,error=(d/(gid+'.error')).read_text()[:180]));continue
        if not new.exists() and not (d/(gid+'.missing')).exists():
            rows.append(dict(**r,error='No retrieval outcome'));continue
        b=p.read_csv(new) if new.exists() else []
        rows.append(compare(r,a,b,boxes[gid],roster))
    controls=[r for r in rows if r['group']=='verified_control']
    # Controls can legitimately acquire corrections, but require both existing validators to pass.
    control_ok=bool(controls) and all(r.get('new',[False,False])[:2]==(True,True) for r in controls)
    problem=[r for r in rows if r['group']!='verified_control']
    summaries={}
    for group in sorted({r['group'] for r in rows}):
        group_rows=[r for r in rows if r['group']==group]
        ok=[r for r in group_rows if 'new' in r]
        summaries[group]=dict(checked=len(group_rows),retrieved=len(ok),errors=len(group_rows)-len(ok),changed=sum(not r['sameOrdered'] for r in ok),
            recovered_shots=sum(r['recover_shots'] for r in ok),recovered_lineup=sum(r['recover_lineup'] for r in ok))
    recovered=[r for r in problem if r.get('recover_shots') or r.get('recover_lineup')]
    result=dict(**meta,report_only=True,controls_passed=control_ok,summary=summaries,candidate_games=len(recovered),results=rows)
    (d/'report.json').write_text(json.dumps(result,indent=2)+'\n')
    lines=['## ESPN morning PBP recovery — report only','',f"Source: `{meta['source_revision']}`",f"Controls: {'PASS' if control_ok else 'FAIL — candidates not confirmed'}",f"Unresolved games checked: {len(problem)}",f"Candidate games with newly verified components: {len(recovered)}",'',
           '| Category | Checked | Changed | Shot recoveries | Lineup recoveries | Errors |','|---|---:|---:|---:|---:|---:|']
    for group,s in summaries.items():
        lines.append(f"| {group} | {s['checked']} | {s['changed']} | {s['recovered_shots']} | {s['recovered_lineup']} | {s['errors']} |")
    for r in recovered:lines.append(f"- {r['id']} ({r['date']}): shots={r['recover_shots']}, lineup={r['recover_lineup']}")
    lines.extend(['','No production files changed. Candidate counts may recur until publishing is separately approved.'])
    report_text='\n'.join(lines)+'\n'
    print(report_text,flush=True)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:f.write(report_text)
    if not control_ok:raise SystemExit('Control validation failed')
    if sum('error' in r for r in problem)>max(3,.1*len(problem)):raise SystemExit('Too many retrieval errors')

if __name__=='__main__':
    {'prepare':prepare,'report':report}[sys.argv[1]](pathlib.Path(sys.argv[2]))
