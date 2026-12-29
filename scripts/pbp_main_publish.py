#!/usr/bin/env python3
"""Production-path recovery overlay. Preserve strict per-game cache, publish
the three existing public paths together. Run after factual validation.
"""
import argparse,json,shutil,tempfile,os
from pathlib import Path
import publish_2027_advanced as pub
import pbp_recovery_stage as stage
import pbp_release_guard as guard
META=Path("data/advanced_2027_recovery_v2_summary.json")
INDEX=Path("data/advanced_2027_recovery_v2_index.json")
SIDE=Path("data/advanced_2027_recovery_v2")
KINDS=("shots","onoff","positions")
PUBLIC=[Path("public")/("portal_"+k+"_2027") for k in KINDS]
def move_tree(src,dst):
    if dst.exists():shutil.rmtree(dst)
    shutil.copytree(src,dst)
def run(root,roster):
    root=root.resolve();roster=roster.resolve()
    previous=stage.read(root/INDEX) if (root/INDEX).exists() else None
    if bool(previous)!=(root/META).is_file():raise ValueError("Incomplete prior recovery metadata")
    with tempfile.TemporaryDirectory(prefix="pbp-main-") as tmp:
        w=Path(tmp);backup=w/"backup";backup.mkdir()
        tracked=[*PUBLIC,SIDE,META,INDEX]
        for rel in tracked:
            if (root/rel).is_dir():shutil.copytree(root/rel,backup/rel)
            elif (root/rel).is_file():
                (backup/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,backup/rel)
        def restore():
            for rel in tracked:
                dst=root/rel
                if dst.is_dir():shutil.rmtree(dst)
                elif dst.exists():dst.unlink()
                src=backup/rel
                if src.is_dir():shutil.copytree(src,dst)
                elif src.is_file():dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
        try:
            # Strict publisher regenerates strict aggregate from immutable
            # per-game cache, so stage never consumes its own previous output.
            pub.publish(root)
            dest=w/"staged";summary=stage.build(root,dest,roster)
            ix=dict(strict=guard.strict_index(root),recovered=guard.recovery_index(dest),counts={k:summary["feeds"][k]["games"] for k in KINDS})
            if previous:
                if summary["through"]<stage.read(backup/META)["through"]:raise ValueError("Recovery cutoff rollback")
                guard.hold_if_regressed(previous,ix)
                # In addition to game evidence, preserve the prior accepted
                # position player profiles when a cumulative gate rejects
                # additional minutes. No recalculation of old role time.
                _,m,docs,new=stage.public_rows(dest,"positions")
                _,_,_,old=stage.public_rows(backup,"positions")
                from pbp_position_guard import retain
                retained,held=retain(old,new,ix["counts"]["positions"])
                if held:
                    for i,d in enumerate(docs):
                        d["players"]={p:r for p,r in retained.items() if int(p)%128==i}
                        pub.save_json(dest/PUBLIC[2]/f"positions_{i:03}.json",d)
                    m["playersWithRoleTime"]=len(retained);m["qa"]["priorReleasePlayerExpansionsHeld"]=len(held)
                    pub.save_json(dest/PUBLIC[2]/"manifest.json",m)
                    summary["feeds"]["positions"]["players"]=len(retained)
                    summary["priorReleasePositionHolds"]=len(held)
            # All writes local; workflow stages paths only if success.
            for rel in PUBLIC:move_tree(dest/rel,root/rel)
            move_tree(dest/SIDE,root/SIDE)
            pub.save_json(root/META,summary);pub.save_json(root/INDEX,ix)
            print("PBP_MAIN_READY="+json.dumps(summary,sort_keys=True),flush=True)
            return summary
        except Exception:
            restore()
            raise
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--roster",type=Path,required=True)
    a=p.parse_args();run(a.root,a.roster)
