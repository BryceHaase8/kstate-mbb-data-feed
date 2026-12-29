#!/usr/bin/env python3
"""Publish ONLY to the dedicated test ref after checking live source heads.
No production, main, or skill-grades-feed writes."""
import argparse,json,os,subprocess,tempfile
from pathlib import Path
import pbp_release_guard as g
TEST="refs/heads/pbp-recovery-test-feed"
def remote(repo,ref):
    s=g.git(repo,"ls-remote","origin",ref)
    return s.split()[0] if s else None
def main(a):
    status=json.loads((a.incoming/"status.json").read_text())
    if status["status"]!="ready":print("No new TEST revision");return
    pins=status["pins"];bundle=a.incoming/"bundle";m=g.check(bundle)
    if m["pins"]!=pins or m["revision"]!=status["revision"]:raise ValueError("Staged revision mismatch")
    # Race-safe publication: exact active branch parent and complete source
    # heads rechecked; future feed changes are handled on the next trigger.
    for ref,key in (("refs/heads/main","valueEspn"),("refs/heads/skill-grades-feed","baselineFeed"),("refs/heads/staging-seven-year-history-2027-roster-identity","roster")):
        if remote(a.repo,ref)!=pins[key]:
            print("HOLD: strict source advanced during build",ref);return
    parent=remote(a.repo,TEST)
    if parent!=status["parentCommit"]:print("HOLD: test branch advanced");return
    with tempfile.TemporaryDirectory() as tmp:
        state=Path(tmp)/"state";subprocess.run(["git","init","--bare","-q",str(state)],check=True)
        # origin uses the authenticated checkout URL only for publishing.
        url=g.git(a.repo,"remote","get-url","origin")
        g.git(state,"remote","add","origin",url)
        # Use credentials from environment; never log token or persist it.
        token=os.environ["GH_TOKEN"]
        import base64
        auth=base64.b64encode(("x-access-token:"+token).encode()).decode()
        env=dict(os.environ,GIT_CONFIG_COUNT="1",GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",GIT_CONFIG_VALUE_0="AUTHORIZATION: basic "+auth)
        def git(*args):return g.git(state,*args,env=env)
        if parent:
            git("fetch","-q","--depth=1","origin",TEST);git("update-ref","refs/heads/pbp-shadow",parent)
        commit=g.activate(state,bundle,parent,pins,allow_same_date=not bool(parent))
        # Repeat live-source checks immediately before single-ref atomic push.
        for ref,key in (("refs/heads/main","valueEspn"),("refs/heads/skill-grades-feed","baselineFeed"),("refs/heads/staging-seven-year-history-2027-roster-identity","roster")):
            if remote(a.repo,ref)!=pins[key]:print("HOLD: source changed before push");return
        git("push","--force-with-lease="+TEST+":"+(parent or ""), "origin",commit+":"+TEST)
        if remote(a.repo,TEST)!=commit:raise ValueError("TEST publication not verified")
        print("PBP_TEST_PUBLISHED="+json.dumps(dict(commit=commit,revision=m["revision"],through=m["through"],sequence=m["sequence"],files=len(m["files"])),sort_keys=True),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=Path,required=True);p.add_argument("--incoming",type=Path,required=True)
    a=p.parse_args();a.repo=a.repo.resolve();a.incoming=a.incoming.resolve();main(a)
