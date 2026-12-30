"""Lightweight readiness check: no proprietary export contents or model runs.
Only requests an existing grade workflow when its two sources are aligned.
The pinned grading entry point remains the authoritative validation gate.
"""
import datetime as dt
import json
import subprocess
import sys
from zoneinfo import ZoneInfo

def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()

def decision(stamp,subject,manifest,coverage,recovery,grades):
    if "refresh synergy pregame exports" not in subject.lower():
        return "hold:unrecognized_export"
    day=(dt.datetime.fromisoformat(stamp).astimezone(ZoneInfo("America/Chicago")).date()-dt.timedelta(days=1)).isoformat()
    if manifest["season"]!=2027 or grades["season"]!=2027:
        raise ValueError("Unexpected season")
    if grades["through"]>=day:
        return "hold:grades_current"
    if manifest["latestGameDate"]!=day:
        return "hold:cutoff_mismatch"
    if coverage["status"]!="COMPLETE" or coverage["verifiedCompletedGames"]!=manifest["gamesVerified"]:
        return "hold:factual_coverage"
    if any(coverage.get(k) for k in ("missingGameIds","scoreMismatchGameIds","sourceErrors","duplicateSourceGameIds","sourceDisappearedDates")):
        return "hold:factual_coverage"
    if recovery.get("policy")!="pbp-recovery-v2.0" or recovery.get("through")!=day or recovery.get("strictCachesPreserved") is not True:
        return "hold:recovery_pending"
    return "dispatch:"+day

def main():
    espn,syn,feed=sys.argv[1:]
    read=lambda r,p:json.loads(git(r,"show","HEAD:"+p))
    print(decision(git(syn,"show","-s","--format=%cI","HEAD"),git(syn,"show","-s","--format=%s","HEAD"),
        read(espn,"public/portal_game_logs_2027/manifest.json"),read(espn,"public/portal_game_logs_2027/coverage.json"),
        read(espn,"data/advanced_2027_recovery_v2_summary.json"),read(feed,"grades.json")))
if __name__=="__main__":
    main()
