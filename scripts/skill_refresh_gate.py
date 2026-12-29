"""Recognize a verified non-DI-only date without weakening any grading checks.

Only a positive, independent match between the published coverage ledger and
ESPN's final scores permits a hold. Unknown or malformed evidence falls through
to the existing pinned validation. No model code or published data is changed.
"""
import datetime as dt
import json
import subprocess
import sys
import urllib.parse
from zoneinfo import ZoneInfo

from check_espn_game_updates import ESPN, get_json


def verified_idle(day, roster, ledger, scoreboard):
    teams = set(roster["teams"])
    if roster["rosterSeason"] != 2027 or len(teams) != 365 or not all(t.isdigit() for t in teams):
        raise ValueError("Unrecognized DI roster")
    scanned = dt.date.fromisoformat(ledger["latestScannedDate"])
    days = int(ledger["routineLookbackDays"])
    if ledger["season"] != 2027 or not 1 <= days <= 220 or not 0 <= (scanned-day).days < days:
        raise ValueError("Date outside verified ledger window")
    key = day.isoformat()
    if key in ledger["unresolvedByDate"] or key in ledger["sourceDisappearedDates"] or any(e["date"] == key for e in ledger["sourceErrors"]):
        raise ValueError("Unresolved coverage")
    expected = ledger["completedByDate"].get(key, {})
    if set(expected) & set(ledger["duplicateSourceGameIds"]):
        raise ValueError("Ambiguous final dates")
    finals = {}
    eligible = 0
    for event in scoreboard["events"]:
        season = event.get("season") or {}
        if season.get("year") not in (None, 2027) or season.get("type") not in (None, 2, 3):
            continue
        if (event.get("status", {}).get("type") or {}).get("completed") is not True:
            continue
        gid = str(event["id"])
        pair = event["competitions"][0]["competitors"]
        ids = [str(t["team"]["id"]) for t in pair]
        if not gid.isdigit() or gid in finals or len(ids) != 2 or len(set(ids)) != 2 or not all(i.isdigit() for i in ids):
            raise ValueError("Malformed or duplicate final")
        count = sum(i in teams for i in ids)
        if count == 0:
            raise ValueError("Unexpected non-DI event in scoreboard")
        scores = sorted(int(float(t["score"])) for t in pair)
        finals[gid] = scores
        eligible += count == 2
    if finals != {gid: sorted(scores) for gid, scores in expected.items()}:
        raise ValueError("Scoreboard and verified ledger disagree")
    return eligible == 0


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def main():
    espn, syn, pin, roster_pin = sys.argv[1:]
    try:
        subject = git(syn, "show", "-s", "--format=%s", pin)
        if "refresh synergy pregame exports" not in subject.lower():
            raise ValueError("Unrecognized Synergy export")
        stamp = dt.datetime.fromisoformat(git(syn, "show", "-s", "--format=%cI", pin))
        day = stamp.astimezone(ZoneInfo("America/Chicago")).date() - dt.timedelta(days=1)
        roster = json.loads(git(espn, "show", roster_pin + ":research_data/staged/roster_2027_fast_ready.json"))
        ledger = json.loads(git(espn, "show", "HEAD:public/portal_game_logs_2027/coverage.json"))
        url = ESPN + "/scoreboard?" + urllib.parse.urlencode({"dates": day.strftime("%Y%m%d"), "groups": "50", "limit": "500"})
        idle = verified_idle(day, roster, ledger, get_json(url))
        if idle:
            print(f"Verified no eligible DI-vs-DI finals for {day}; retain prior grade cutoff; any backlog remains pending.", file=sys.stderr)
            print("hold")
            return
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, subprocess.CalledProcessError) as error:
        print(f"Holiday hold not verified; using existing full validation: {error}", file=sys.stderr)
    print("calculate")


if __name__ == "__main__":
    main()
