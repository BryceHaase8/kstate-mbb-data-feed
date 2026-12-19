"""One bulk hoopR roster audit. Exact ESPN pair; no deletions or staff/NIL writes."""
import json, re, urllib.request, datetime as dt
from collections import defaultdict, Counter
from pathlib import Path
import pyarrow.parquet as pq

STAGE=Path("research_data/staged")
FAST=STAGE/"roster_2027_fast_ready.json"
COMPACT=STAGE/"roster_2027_site_compact_ready.json"
OUT=STAGE/"roster_2027_hoopr_20261219_audit.json"
PIN="3b32b93d2cd4a9bcd294a64402bd03a435936189"
URL=f"https://raw.githubusercontent.com/sportsdataverse/hoopR-mbb-data/{PIN}/mbb/rosters/parquet/rosters_2027.parquet"
FACT="https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/main/public/portal_factual_data.json"
def download(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"KState-hoopR-roster-audit"}),timeout=60) as r:
        return r.read()
def height(v):
    s=str(v or "").strip()
    m=re.fullmatch(r"([4-8])\s*['’-]\s*(\d{1,2})\s*(?:\"|″)?",s)
    if m and int(m[2])<12: n=int(m[1])*12+int(m[2])
    elif re.fullmatch(r"\d{2}(?:\.0)?",s): n=int(float(s))
    else: return None
    return n if 60<=n<=100 else None
def weight(v):
    m=re.fullmatch(r"(\d{2,3})(?:\.0)?\s*(?:lbs?\.?|pounds?)?",str(v or "").strip(),re.I)
    return int(m[1]) if m and 90<=int(m[1])<=400 else None
def headshot(v,aid):
    s=str(v or "").strip()
    return s if re.fullmatch(r"https://(?:[a-z0-9-]+\.)*espncdn\.com/[^?#]+/"+aid+r"\.(?:png|jpe?g|webp)(?:\?[^#]*)?",s,re.I) else None
def bio(r,aid):
    return {"height":height(r.get("height")),"weight":weight(r.get("weight")),"headshot":headshot(r.get("headshot_href"),aid)}
def normalized_values(rows,aid):
    b=[bio(r,aid) for r in rows]
    out={};conflicts=[]
    for k in ("height","weight","headshot"):
        v={r[k] for r in b if r[k] is not None}
        out[k]=next(iter(v)) if len(v)==1 else None
        if len(v)>1: conflicts.append(k)
    return out,conflicts
def main():
    fast=json.loads(FAST.read_text()); compact=json.loads(COMPACT.read_text())
    assert fast["schemaVersion"]==3 and fast["rosterSeason"]==2027 and len(fast["teams"])>=350
    teamset=set(fast["teams"]); rows=fast["players"]; objects=compact["players"]
    def key(r): return str(r[0]),str(r[2])
    def objkey(r): return str(r["espnAthleteId"]),str(r["teamId"])
    fm={key(r):r for r in rows}; cm={objkey(r):r for r in objects}
    assert len(fm)==len(rows)==len(cm)==len(objects) and fm.keys()==cm.keys()
    assert len({k[0] for k in fm})==len(fm)
    import io
    cols=["season","team_id","athlete_id","display_name","full_name","position_abbreviation","height","weight","headshot_href","experience_display_value","status_type"]
    table=pq.read_table(io.BytesIO(download(URL)),columns=cols)
    groups=defaultdict(list)
    for r in table.to_pylist():
        aid=str(r["athlete_id"]); tid=str(r["team_id"])
        if r["season"]==2027 and aid.isdigit() and tid in teamset: groups[(aid,tid)].append(r)
    covered={k[1] for k in groups}; assert len(covered)>=350, f"Only {len(covered)} teams; abort"
    factual=json.loads(download(FACT))
    current=set()
    for aid,p in factual["players"].items():
        for s in p.get("seasons",[]):
            if str(s.get("season"))=="2027": current.add((str(aid),str(s.get("teamId"))))
    # Zero-only fallbacks are additional known site identities, not novel candidates.
    zero=set()
    for p in STAGE.glob("roster_2027_zero*ready.json"):
        x=json.loads(p.read_text())
        for r in x.get("players",[]):
            zero.add(objkey(r) if isinstance(r,dict) else key(r))
    known=set(fm)|current|zero
    known_ids={k[0] for k in known}; source_teams=defaultdict(set)
    for aid,tid in groups: source_teams[aid].add(tid)
    counts=Counter();changes=[];conflicts=[];new=[];already=[];team_review=[]
    for k,src in sorted(groups.items()):
        aid,tid=k; b,conf=normalized_values(src,aid)
        if conf: conflicts.append({"athleteId":aid,"teamId":tid,"fields":conf})
        name=next((r.get("display_name") or r.get("full_name") for r in src if r.get("display_name") or r.get("full_name")),"")
        if k not in fm:
            rec={"athleteId":aid,"teamId":tid,"team":fast["teams"][tid],"name":name,**b,"position":src[0].get("position_abbreviation"),"classEvidence":src[0].get("experience_display_value"),"status":src[0].get("status_type")}
            if k in known: already.append(rec)
            elif aid in known_ids or len(source_teams[aid])>1: team_review.append(rec)
            else: new.append(rec)
            continue
        row=fm[k]; obj=cm[k]
        for field,idx,parse in [("height",4,height),("weight",5,weight),("headshot",9,lambda v: str(v or "").strip() or None)]:
            val=b[field]
            if val is None: continue
            old=row[idx] if len(row)>idx else None
            if parse(old)==val and parse(obj.get(field))==val: continue
            # Same photo path with query changes only is not a new image.
            if field=="headshot" and all(str(v or "").split("?")[0]==val.split("?")[0] for v in (old,obj.get(field))): continue
            value=f"{val//12}' {val%12}\"" if field=="height" else f"{val} lbs" if field=="weight" else val
            counts[field+("Filled" if not (parse(old) or parse(obj.get(field))) else "Changed")]+=1
            changes.append({"athleteId":aid,"teamId":tid,"name":row[1],"field":field,"before":old,"after":value})
            while len(row)<=idx: row.append("")
            row[idx]=value;obj[field]=value
    assert set(map(key,rows))==set(fm) and set(map(objkey,objects))==set(cm)
    report={"asOf":dt.datetime.now(dt.timezone.utc).isoformat(),"sourceCommit":PIN,"sourceRows":table.num_rows,"diExactPairs":len(groups),"teamsRequested":len(teamset),"teamsCovered":len(covered),"missingTeams":sorted(teamset-covered),"rosterBefore":len(fm),"matched":len(set(fm)&set(groups)),"rosterAfter":len(fm),"bioChanges":dict(counts),"uniqueUpdatedPlayers":len({(r["athleteId"],r["teamId"]) for r in changes}),"newCandidateCount":len(new),"alreadyKnownOutsideStage":len(already),"teamConflictCount":len(team_review),"conflictingSourceFields":len(conflicts),"changes":changes,"newCandidates":new,"alreadyKnown":already,"teamReview":team_review,"fieldConflicts":conflicts,"notes":"Exact pair only, no roster removals or membership admissions; new candidates require review. No staff data, eligibility, NIL or model writes. Both candidate roster files updated on isolated review branch."}
    FAST.write_text(json.dumps(fast,ensure_ascii=False,separators=(",",":"))+"\n")
    COMPACT.write_text(json.dumps(compact,ensure_ascii=False,separators=(",",":"))+"\n")
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if not isinstance(v,list)},indent=2))
if __name__=="__main__": main()
