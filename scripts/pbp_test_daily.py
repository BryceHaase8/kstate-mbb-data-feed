#!/usr/bin/env python3
"""Build a matched daily TEST release, no production writes. Source metadata
comes from the real existing strict chain. Previous accepted test evidence
and profile stability state are checked before an update.
"""
import argparse,os,json,shutil,sys,subprocess,tempfile
from pathlib import Path
import pbp_daily_integration as daily
import pbp_downstream_integration as d
import pbp_release_guard as guard
import pbp_recovery_stage as s
from pbp_source_select import select,Hold
REF="refs/heads/pbp-recovery-test-feed"
LOCAL="refs/heads/pbp-shadow"

def main(a):
    for k in ("repo","syn","defense","battle","history","out","profile","fit","fit_research","strategy","state"):
        setattr(a,k,getattr(a,k).resolve())
    # The caller pins heads once. The publish job rechecks them and CAS.
    a.out.mkdir(parents=True,exist_ok=False)
    def report(status,reason,**extra):
        obj=dict(status=status,reason=reason,**extra);guard.write(a.out/"status.json",obj)
        print("PBP_AUTO_STATUS="+json.dumps(obj,sort_keys=True),flush=True)
    try:selection=select(a.repo,a.syn,a.main,a.feed,a.roster,a.model_code)
    except Hold as e:report("hold",str(e));return
    pins=selection["pins"];prior=selection["prior"];a.day=selection["through"];a.espn=pins["espn"];a.synpin=pins["gradeSynergy"]
    guard.pins_valid(pins)
    # State is a bare local Git repo. Import only the previous test revision.
    previous=guard.current(a.state,LOCAL);old=None
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        if previous:
            a.prev_release=root/"previous"
            d.archive(a.state,previous,a.prev_release,*guard.git(a.state,"ls-tree","--name-only",previous).splitlines())
            old=guard.check(a.prev_release)
            if old["through"]>a.day:report("hold","Date rollback");return
            if old["through"]==a.day:
                if old["pins"]==pins:report("unchanged","Already published exact revision",through=a.day);return
                report("hold","Same-date replacement requires separate approved release",through=a.day);return
            if old["through"]!=prior["through"]:
                report("hold","Previous recovered profile state not aligned to prior strict profile date");return
            for rootrepo,rev in [(a.repo,old["pins"]["profileEspn"]),(a.repo,old["pins"]["roster"]),(a.syn,old["pins"]["gradeSynergy"])]:
                subprocess.run(["git","-C",str(rootrepo),"fetch","-q","--depth=1","origin",rev],check=True)
        else:a.prev_release=None
        a.published=root/"published"
        d.archive(a.repo,a.feed,a.published,"grades.json","possession.json","profiles.json","system-fit.json","strategy/value-2028.json")
        # The tested runner checks full strict parity before building a
        # candidate. Parameterize existing pins, not any model formulas.
        d.PROFILE_ESPN=pins["profileEspn"];d.PREV_FEED=prior["feed"];d.PREV_ESPN=prior["espn"];d.PREV_SYN=prior["synergy"];d.PREV_ROSTER=prior["roster"]
        d.FIT_SYN=pins["fitSynergy"];d.VALUE_ESPN=pins["valueEspn"];d.FEED=pins["baselineFeed"];d.ROSTER=pins["roster"]
        a.expected=False
        # Existing runner requires an absent output dir; keep its summary
        # separate from status and the candidate release payload.
        status_dir=a.out;a.out=status_dir/"calculation"
        def finish(a,work,src,st,candidate,result):
            release=status_dir/"bundle";release.mkdir()
            for k in guard.KINDS:
                rel=Path("public")/f"portal_{k}_2027";shutil.copytree(st/rel,release/rel)
            shutil.copytree(st/"data/advanced_2027_recovery_v2",release/"data/advanced_2027_recovery_v2")
            for f in guard.MODELS:
                target=release/f;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(candidate/Path(f).name,target)
            summary=s.read(st/"summary.json")
            ix=dict(strict=guard.strict_index(src),recovered=guard.recovery_index(st),counts={k:summary["feeds"][k]["games"] for k in guard.KINDS})
            if old:
                try:guard.hold_if_regressed(s.read(a.prev_release/"recovery/evidence-index.json"),ix)
                except ValueError as exc:
                    shutil.rmtree(release);report("hold",str(exc),through=a.day);return
            guard.write(release/"recovery/summary.json",summary);guard.write(release/"recovery/evidence-index.json",ix);guard.write(release/"recovery/source-pins.json",pins)
            m=guard.manifest(release,old["revision"] if old else None,old["sequence"]+1 if old else 1,pins)
            guard.write(release/"release.json",m)
            commit=guard.activate(a.state,release,previous,pins,allow_same_date=not bool(old))
            # Public candidate output only; no private fit matrices, raw
            # Synergy inputs, staff records, or private model state.
            report("ready","Complete matched TEST bundle",through=a.day,pins=pins,parentCommit=previous,localCommit=commit,revision=m["revision"],sequence=m["sequence"],files=len(m["files"]))
        a.release_callback=finish
        # report closes over a.out; retain status path while daily runner
        # uses its calculation subdirectory.
        def report(status,reason,**extra):
            obj=dict(status=status,reason=reason,**extra);guard.write(status_dir/"status.json",obj)
            print("PBP_AUTO_STATUS="+json.dumps(obj,sort_keys=True),flush=True)
        daily.run(a,d.downstream)
        if not (status_dir/"status.json").exists():raise ValueError("Release callback did not finish")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("repo","syn","defense","battle","history","out","profile","fit","fit-research","strategy","state"):p.add_argument("--"+k,type=Path,required=True)
    for k in ("main","feed","roster","model-code"):p.add_argument("--"+k,required=True)
    main(p.parse_args())
