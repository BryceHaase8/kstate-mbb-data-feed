"""Check for a successfully completed recovery in today's Central-time window."""
import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

ZONE = ZoneInfo("America/Chicago")
MARKER = "Recovery completed"

def local_day(now):
    return now.astimezone(ZONE).date()

def completed_today(runs, jobs_for, now, current_id):
    day = local_day(now)
    for run in runs:
        if str(run["id"]) == str(current_id) or run.get("head_branch") != "main":
            continue
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            continue
        started = dt.datetime.fromisoformat(run["created_at"].replace("Z", "+00:00"))
        if local_day(started) != day:
            continue
        if any(j.get("name") == MARKER and j.get("conclusion") == "success"
               for j in jobs_for(run["id"])):
            return run["id"]
    return None

def paginate(url, field):
    token = os.environ["GH_TOKEN"]
    page = 1
    while True:
        sep = "&" if "?" in url else "?"
        req = urllib.request.Request(
            f"{url}{sep}per_page=100&page={page}",
            headers={"Authorization": "Bearer " + token,
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        with urllib.request.urlopen(req, timeout=30) as response:
            rows = json.load(response)[field]
        yield from rows
        if len(rows) < 100:
            return
        page += 1

def main():
    now = dt.datetime.now(dt.timezone.utc)
    midnight = dt.datetime.combine(local_day(now), dt.time.min, tzinfo=ZONE)
    start = midnight.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    api = os.environ["GITHUB_API_URL"] + "/repos/" + os.environ["GITHUB_REPOSITORY"]
    query = urllib.parse.urlencode({"branch": "main", "status": "success", "created": ">=" + start})
    runs = paginate(api + "/actions/workflows/pbp-morning-report.yml/runs?" + query, "workflow_runs")
    previous = completed_today(runs, lambda rid: paginate(api + f"/actions/runs/{rid}/jobs?filter=latest", "jobs"),
                               now, os.environ["GITHUB_RUN_ID"])
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write("run=" + ("false" if previous else "true") + "\n")
    message = (f"Recovery already completed today in run {previous}; skip expensive retrieval."
               if previous else "No completed recovery today; run the full validated recovery.")
    print(message)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
        f.write(message + "\n")

if __name__ == "__main__":
    main()
