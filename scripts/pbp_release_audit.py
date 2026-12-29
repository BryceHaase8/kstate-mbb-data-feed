"""Exercise the entire validated candidate as a local coordinated release."""
import json,os,shutil,subprocess,tempfile
from pathlib import Path
import pbp_release_guard as g
import pbp_recovery_stage as s

def run(a,root,src,st,candidate,result):
    release=root/"release-bundle";release.mkdir()
    for k in g.KINDS:
        rel=Path("public")/f"portal_{k}_2027"
        shutil.copytree(st/rel,release/rel)
    shutil.copytree(st/"data/advanced_2027_recovery_v2",release/"data/advanced_2027_recovery_v2")
    for f in g.MODELS:
        srcfile=candidate/Path(f).name
        target=release/f;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(srcfile,target)
    pins=dict(espn=a.espn,gradeSynergy=a.synpin,profileEspn="2419a33ae1259308db0bc70171a3fd7d8b584bea",fitSynergy="d8b9c66ecb38e00b9520b53f3f2a319d6fc7f53f",roster=a.roster,baselineFeed="d4cd53a0feaf138e182c1cb8d0ee06e28bc86cf1",valueEspn="eb5e381dc7853079cc5c3084e3dfea774dd42697",modelCode=os.environ["GITHUB_SHA"])
    summary=s.read(st/"summary.json");ix=dict(strict=g.strict_index(src),recovered=g.recovery_index(st),counts={k:summary["feeds"][k]["games"] for k in g.KINDS})
    g.write(release/"recovery/summary.json",summary);g.write(release/"recovery/evidence-index.json",ix);g.write(release/"recovery/source-pins.json",pins)
    def seal(parent,sequence):
        f=release/"release.json"
        if f.exists():f.unlink()
        m=g.manifest(release,parent,sequence,pins);g.write(f,m);return m
    first=seal(None,1)
    repo=root/"local-release.git";subprocess.run(["git","init","--bare","-q",str(repo)],check=True)
    ref="refs/heads/pbp-shadow";passed=[]
    def reject(label,func,expected):
        try:func()
        except (ValueError,subprocess.CalledProcessError):pass
        else:raise AssertionError("Expected rejection: "+label)
        assert g.current(repo,ref)==expected
        passed.append(label)
    reject("unapproved_bootstrap",lambda:g.activate(repo,release,None,pins),None)
    commit=g.activate(repo,release,None,pins,allow_same_date=True)
    assert g.current(repo,ref)==commit
    assert g.activate(repo,release,commit,pins,allow_same_date=True)==commit
    passed.append("identical_retry_noop")
    reject("identical_retry_changed_pin",lambda:g.activate(repo,release,commit,dict(pins,roster="0"*40),True),commit)
    # Pin each output to a single commit; no cross-branch partial snapshot.
    for f,h in first["files"].items():
        data=subprocess.check_output(["git","-C",str(repo),"show",commit+":"+f])
        assert g.hashbytes(data)==h
    passed.append("all_committed_payloads_exact")
    reject("stale_writer",lambda:g.activate(repo,release,None,pins,True),commit)
    changed=dict(pins,roster="0"*40)
    # Same-date retry must verify pins too, even when content is unchanged.
    second=seal(first["revision"],2)
    reject("same_date_unapproved",lambda:g.activate(repo,release,commit,pins),commit)
    reject("changed_source_pin",lambda:g.activate(repo,release,commit,changed,True),commit)
    f=release/"grades.json";raw=f.read_bytes();f.write_bytes(raw+b" ")
    reject("payload_tamper",lambda:g.activate(repo,release,commit,pins,True),commit);f.write_bytes(raw)
    f=release/"profiles.json";raw=f.read_bytes();f.unlink()
    reject("partial_bundle",lambda:g.activate(repo,release,commit,pins,True),commit);f.write_bytes(raw)
    # Simulate a later ESPN correction dropping one previously recovered game.
    # The coherent previous release must stay available, never a partial update.
    game=next(iter(ix["recovered"]));f=release/"data/advanced_2027_recovery_v2"/(game+".json.gz");raw=f.read_bytes();f.unlink()
    altered=json.loads(json.dumps(ix));del altered["recovered"][game]
    g.write(release/"recovery/evidence-index.json",altered)
    g.write(release/"recovery/summary.json",dict(summary,sidecarGames=summary["sidecarGames"]-1))
    seal(first["revision"],2)
    reject("recovered_game_missing_hold",lambda:g.activate(repo,release,commit,pins,True),commit)
    f.write_bytes(raw);g.write(release/"recovery/evidence-index.json",ix);g.write(release/"recovery/summary.json",summary)
    second=seal(first["revision"],2)
    next_commit=g.activate(repo,release,commit,pins,True)
    assert g.current(repo,ref)==next_commit and g.git(repo,"rev-parse",next_commit+"^")==commit
    passed.append("approved_same_date_atomic_revision")
    reject("stale_parent_after_advance",lambda:g.activate(repo,release,commit,pins,True),next_commit)
    result["releaseGuard"]=dict(passed=passed,tests=len(passed),bundleFiles=len(second["files"]),recoveredGames=len(ix["recovered"]),strictGames=len(ix["strict"]),through=second["through"],revision=second["revision"],localOnly=True)
    g.write(a.out/"summary.json",result)
    print("PBP_RELEASE_GUARD="+json.dumps(result["releaseGuard"],sort_keys=True),flush=True)
