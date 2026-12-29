"""Run the real main publisher twice and confirm hold restores old feeds."""
import argparse,json,shutil,sys
from pathlib import Path
import pbp_main_publish as p
import pbp_recovery_stage as s
def main(a):
    root=a.root.resolve();roster=a.roster.resolve()
    old=s.read(root/"public/portal_positions_2027/manifest.json")
    first=p.run(root,roster)
    assert first["added"]=={"shots":35,"onoff":60,"positions":211},first
    assert first["feeds"]["positions"]["players"]==4495
    ix=s.read(root/p.INDEX);assert len(ix["recovered"])==213 and len(ix["strict"])==2187
    def hashes():
        return {str(f.relative_to(root)):s.sha(f) for rel in [*p.PUBLIC,p.SIDE] for f in (root/rel).glob("*") if f.is_file()} | {str(k):s.sha(root/k) for k in (p.META,p.INDEX)}
    before=hashes()
    second=p.run(root,roster);assert first["feeds"]==second["feeds"]
    assert s.read(root/p.INDEX)==ix
    # Inject changed previous evidence to exercise real fail-closed restore.
    bad=json.loads(json.dumps(ix));bad["recovered"][next(iter(bad["recovered"]))]="0"*64
    p.pub.save_json(root/p.INDEX,bad);pre=hashes()
    try:p.run(root,roster)
    except ValueError as e:assert "Recovered evidence changed/missing" in str(e),e
    else:raise AssertionError("Expected evidence hold")
    assert hashes()==pre,"Failed build changed website files"
    p.pub.save_json(root/p.INDEX,ix)
    print("MAIN_PATH_VALIDATION="+json.dumps(dict(added=first["added"],positionPlayers=4495,recovered=213,strict=2187,rerunExact=True,holdRestored=True,websitePaths=[str(x) for x in p.PUBLIC]),sort_keys=True),flush=True)
if __name__=="__main__":
    q=argparse.ArgumentParser();q.add_argument("--root",type=Path,required=True);q.add_argument("--roster",type=Path,required=True);main(q.parse_args())
