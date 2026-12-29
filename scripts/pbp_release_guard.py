"""Coordinated PBP release guard. Local Git object store only; no network.
One complete immutable tree, one compare-and-swap ref. A hold never replaces
the last accepted revision. This module does not activate production readers.
"""
import hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
from datetime import date
from collections import Counter
import pbp_recovery_stage as s
from pbp_recovery_reader import read_game
POLICY=s.POLICY
MODELS={"grades.json":"grades","possession.json":"possessionBattle","profiles.json":"players","system-fit.json":"players","strategy/value-2028.json":"players"}
KINDS=("shots","onoff","positions")
REQUIRED_PINS={"espn","gradeSynergy","profileEspn","fitSynergy","roster","baselineFeed","valueEspn","modelCode"}
HEX=re.compile(r"[0-9a-f]{40}")
SHA=re.compile(r"[0-9a-f]{64}")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def hashbytes(b):return hashlib.sha256(b).hexdigest()
def write(path,obj):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(canonical(obj)+b"\n")
def day(x):return isinstance(x,str) and date.fromisoformat(x).isoformat()==x
def pins_valid(p):
    need(set(p)==REQUIRED_PINS and all(isinstance(x,str) and HEX.fullmatch(x) for x in p.values()),"Invalid source pins")
def strict_index(root):
    out={}
    for p in sorted((root/"data/advanced_2027_verified_games").glob("*.json")):
        d=s.read(p);gid=p.stem
        need(d["schemaVersion"]==1 and d["season"]==2027 and str(d["gameId"])==gid,"Strict game schema")
        out[gid]={k:None if d.get(k) is None else hashbytes(canonical(d[k])) for k in ("shots","lineup")}
    return out
def recovery_index(root):
    out={}
    for p in sorted((root/"data/advanced_2027_recovery_v2").glob("*.json.gz")):
        d=read_game(p);out[d["gameId"]]=hashbytes(canonical(d))
    return out
def hold_if_regressed(old,new):
    # Current V2 release requires old sidecar evidence to remain EXACT.
    # A changed or promoted game must be independently re-certified rather
    # than reusing stale evidence or silently dropping it from the models.
    for gid,d in old["strict"].items():
        n=new["strict"].get(gid,{})
        for k,v in d.items():
            if v is not None:need(n.get(k)==v,"Strict cache regression: "+gid+":"+k)
    for gid,d in old["recovered"].items():
        need(new["recovered"].get(gid)==d,"Recovered evidence changed/missing: "+gid)
    for k,v in old["counts"].items():need(new["counts"][k]>=v,"Game coverage regression: "+k)
def validate_models(root,through):
    docs={f:s.read(root/f) for f in MODELS}
    for f,d in docs.items():
        need(d["through"]==through,"Mixed analytical cutoffs: "+f)
        need(d["season"]==(2028 if f.startswith("strategy/") else 2027),"Wrong model season")
    g=docs["grades.json"];keys=set(g["grades"]);n=len(keys)
    need(n>=5500 and g["count"]==n,"Grade identity coverage")
    fields=set(next(iter(g["grades"].values())))
    need(len(fields)==20 and all(set(v)==fields and all(type(x)==int and 0<=x<=100 for x in v.values()) for v in g["grades"].values()),"Invalid grades")
    for f in ("possession.json","profiles.json","system-fit.json"):
        d=docs[f];need(d["count"]==n and set(d[MODELS[f]])==keys,"Model identity mismatch: "+f)
    p=docs["possession.json"]["possessionBattle"];need(all(type(x)==int and 0<=x<=100 for x in p.values()),"Invalid possession")
    for p in docs["profiles.json"]["players"].values():
        need(set(p)=={"position","archetype","traits"} and p["position"] in ("Guard","Wing","Forward","Big") and isinstance(p["traits"],list) and len(p["traits"])<=6 and len(set(p["traits"]))==len(p["traits"]),"Invalid profile")
    f=docs["system-fit.json"]
    need(f["version"]==5 and f["fields"]==["systemFit","efficiency"] and day(f["synergyThrough"]) and f["synergyThrough"]<=through,"Fit envelope")
    need(all(isinstance(r,list) and len(r)==2 and type(r[0])==int and all(type(v) in (float,int) and 0<=v<=100 for v in r) for r in f["players"].values()),"Invalid fit")
    v=docs["strategy/value-2028.json"]
    need(v["profilesThrough"]==v["fitThrough"]==through and day(v["asOf"]) and v["asOf"]>=through,"Unmatched roster value")
    need(len(v["players"])>4000 and set(v["players"])<=keys,"Roster value identity mismatch")
    return n
def files(root):
    paths=set(MODELS)|{"recovery/summary.json","recovery/evidence-index.json","recovery/source-pins.json"}
    for k in KINDS:
        folder="public/portal_"+k+"_2027/"
        paths.add(folder+"manifest.json")
        paths.update(folder+f"{k}_{i:03}.json" for i in range(128))
    paths.update(str(p.relative_to(root)) for p in (root/"data/advanced_2027_recovery_v2").glob("*.json.gz"))
    return sorted(paths)
def manifest(root,previous,sequence,pins):
    pins_valid(pins)
    summary=s.read(root/"recovery/summary.json");through=summary["through"]
    need(day(through) and summary["policy"]==POLICY,"Invalid recovery policy/date")
    need(s.read(root/"recovery/source-pins.json")==pins,"Unmatched source pins")
    n=validate_models(root,through)
    ix=s.read(root/"recovery/evidence-index.json")
    need(set(ix)=={"strict","recovered","counts"} and ix["recovered"]==recovery_index(root),"Recovery index mismatch")
    need(len(ix["recovered"])==summary["sidecarGames"],"Missing sidecar evidence")
    for k in KINDS:
        _,m,_,rows=s.public_rows(root,k)
        need(m["gamesVerified"]==summary["feeds"][k]["games"]==ix["counts"][k] and len(rows)==summary["feeds"][k]["players"],"PBP aggregate manifest mismatch: "+k)
        if k=="positions":need(m["coveragePolicy"]=="independent_position_minutes_v2","Missing independent position contract")
    hashes={p:s.sha(root/p) for p in files(root)}
    actual={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
    need(actual==set(hashes),"Unexpected or missing release file")
    payload=dict(schema=1,policy=POLICY,through=through,sequence=sequence,parent=previous,pins=pins,playerCount=n,files=hashes)
    return dict(payload,revision=hashbytes(canonical(payload)))
def check(root):
    m=s.read(root/"release.json")
    body={k:v for k,v in m.items() if k!="revision"}
    need(m["revision"]==hashbytes(canonical(body)) and m["schema"]==1 and m["policy"]==POLICY,"Invalid revision")
    pins_valid(m["pins"]);need(day(m["through"]) and type(m["sequence"])==int and m["sequence"]>0,"Invalid revision sequence")
    expected=set(files(root));need(set(m["files"])==expected,"Incomplete bundle")
    actual={str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
    need(actual==expected|{"release.json"},"Unexpected file in release")
    for p,h in m["files"].items():need(not (root/p).is_symlink() and SHA.fullmatch(h) and s.sha(root/p)==h,"Bundle hash mismatch: "+p)
    need(validate_models(root,m["through"])==m["playerCount"],"Bundle player count mismatch")
    need(s.read(root/"recovery/source-pins.json")==m["pins"],"Bundle pin mismatch")
    return m
def transition(old,new,expected_pins,allow_same_date=False):
    # Parent revision and all input pins must still match at publication.
    pins_valid(expected_pins);need(new["pins"]==expected_pins,"Sources changed during build")
    if old is None:
        need(new["parent"] is None and new["sequence"]==1,"Invalid bootstrap")
        need(allow_same_date,"Explicit initial activation required")
        return
    if old==new:return
    need(new["parent"]==old["revision"] and new["sequence"]==old["sequence"]+1,"Stale parent or nonmonotone revision")
    need(new["through"]>=old["through"],"Date rollback")
    if new["through"]==old["through"]:need(allow_same_date,"Same-date release requires explicit approval")
def git(repo,*args,env=None,input=None):
    return subprocess.check_output(["git","-C",str(repo),*map(str,args)],env=env,input=input).decode().strip()
def current(repo,ref):
    p=subprocess.run(["git","-C",str(repo),"rev-parse","--verify",ref],capture_output=True,text=True)
    return p.stdout.strip() if p.returncode==0 else None
def activate(repo,root,expected_ref,expected_pins,allow_same_date=False,ref="refs/heads/pbp-shadow"):
    # Test-only local namespace. No remote publishing and no main/feed writes.
    need(ref=="refs/heads/pbp-shadow","Forbidden activation ref")
    need(current(repo,ref)==expected_ref,"Active ref changed")
    new=check(root)
    pins_valid(expected_pins);need(new["pins"]==expected_pins,"Sources changed during build")
    if expected_ref:
        old=json.loads(git(repo,"show",expected_ref+":release.json"))
        old_ix=json.loads(git(repo,"show",expected_ref+":recovery/evidence-index.json"))
        hold_if_regressed(old_ix,s.read(root/"recovery/evidence-index.json"))
        if old==new:return expected_ref
    else:old=None
    transition(old,new,expected_pins,allow_same_date)
    with tempfile.TemporaryDirectory() as d:
        env=dict(os.environ,GIT_INDEX_FILE=d+"/index",GIT_AUTHOR_NAME="PBP shadow",GIT_AUTHOR_EMAIL="shadow@invalid",GIT_COMMITTER_NAME="PBP shadow",GIT_COMMITTER_EMAIL="shadow@invalid")
        git(repo,"read-tree","--empty",env=env)
        for rel in [*new["files"],"release.json"]:
            oid=git(repo,"hash-object","-w",str((root/rel).resolve()),env=env)
            git(repo,"update-index","--add","--cacheinfo","100644,"+oid+","+rel,env=env)
        tree=git(repo,"write-tree",env=env)
        args=["commit-tree",tree,"-m","PBP shadow release "+new["revision"]]
        if expected_ref:args.extend(["-p",expected_ref])
        commit=git(repo,*args,env=env)
        # Recheck complete bundle before CAS; failed CAS cannot replace a
        # concurrent winner. Readers must pin commit once, not fetch HEAD per file.
        need(check(root)==new,"Bundle mutated while staging")
        git(repo,"update-ref",ref,commit,expected_ref or "0"*40)
        return commit
