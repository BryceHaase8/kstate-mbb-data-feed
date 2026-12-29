"""Select the existing matched production snapshots, without changing them.
Missing or mixed cutoffs hold; an unrecognized source contract fails closed.
"""
from datetime import datetime,date,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import json,re,subprocess
class Hold(ValueError):pass
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*map(str,args)],text=True).strip()
def read(repo,rev,path):return json.loads(git(repo,"show",rev+":"+path))
def profile_pins(repo,commit):
    parts=git(repo,"show","-s","--format=%s",commit).split()
    if len(parts)!=4 or parts[0]!="Profiles-v42" or not all(re.fullmatch("[0-9a-f]{40}",p) for p in parts[1:]):
        raise ValueError("Unrecognized profile source metadata")
    return parts[1:]
def cutoff(doc):
    d=doc["through"]
    if date.fromisoformat(d).isoformat()!=d:raise ValueError("Invalid cutoff")
    return d
def select(repo,syn,main,feed,roster,model):
    docs={f:read(repo,feed,f+".json") for f in ("grades","possession","profiles","system-fit","stock-v6","roster-2028","impact","strategy/value-2028")}
    through=cutoff(docs["grades"])
    if any(cutoff(v)!=through for v in docs.values()):raise Hold("Strict production chain not yet aligned")
    v=docs["strategy/value-2028"]
    if v["profilesThrough"]!=through or v["fitThrough"]!=through or v["asOf"]!=docs["stock-v6"]["asOf"]:raise Hold("Roster value not aligned")
    g=docs["grades"]
    for f,k in (("possession","possessionBattle"),("profiles","players"),("system-fit","players")):
        if docs[f]["count"]!=g["count"] or docs[f][k].keys()!=g["grades"].keys():raise Hold("Model identity mismatch")
    main_day=read(repo,main,"public/portal_game_logs_2027/manifest.json")["latestGameDate"]
    if main_day!=through:raise Hold("Latest factual cutoff and analytical chain differ")
    commits=git(repo,"log","-2","--format=%H",feed,"--","profiles.json").splitlines()
    if len(commits)!=2:raise ValueError("Missing previous profile state")
    cur,prior=commits
    ep,sp,rp=profile_pins(repo,cur);pep,psp,prp=profile_pins(repo,prior)
    if rp!=roster:raise Hold("Canonical roster changed since profiles")
    old=read(repo,prior,"profiles.json")
    if cutoff(old)>=through:raise ValueError("Nonmonotone profile dates")
    # Fetch exact previous source objects (not latest substitutes).
    for root,rev in ((repo,ep),(repo,pep),(repo,prp),(syn,sp),(syn,psp)):
        subprocess.run(["git","-C",str(root),"fetch","-q","--depth=1","origin",rev],check=True)
    if read(repo,ep,"public/portal_game_logs_2027/manifest.json")["latestGameDate"]!=through:raise Hold("Profile factual cutoff mismatch")
    stamp=datetime.fromisoformat(git(syn,"show","-s","--format=%cI",sp)).astimezone(ZoneInfo("America/Chicago"))
    if (stamp.date()-timedelta(days=1)).isoformat()!=through or "refresh synergy pregame exports" not in git(syn,"show","-s","--format=%s",sp).lower():raise Hold("Unmatched pregame Synergy export")
    fp=git(syn,"rev-list","-1","--before="+through+"T23:59:59Z","HEAD")
    if not fp or git(syn,"show","-s","--format=%cs",fp)!=docs["system-fit"]["synergyThrough"]:raise Hold("Fit Synergy pin unavailable")
    pins=dict(espn=ep,gradeSynergy=sp,profileEspn=ep,fitSynergy=fp,roster=rp,baselineFeed=feed,valueEspn=main,modelCode=model)
    return dict(through=through,pins=pins,prior=dict(feed=prior,espn=pep,synergy=psp,roster=prp,through=cutoff(old)))
