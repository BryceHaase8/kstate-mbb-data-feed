"""Fail-closed recovery replay access, separate from legacy cache readers.
Passing this gate is necessary, NOT sufficient; consumers MUST run their
existing event/box/identity reconciliation on returned replay input.
"""
import gzip,json
from pathlib import Path
POLICY="pbp-recovery-v2.0"
REQUIRED={"rim":{"shot"},"disruption":{"shot","tov"},"oreb":{"shot","oreb","dreb"},"dreb":{"shot","oreb","dreb"},"possession":{"shot","ft","oreb","dreb"}}
TYPES={"shot","ft","oreb","dreb","tov","stl","blk","pf"}

def read_game(path):
    with gzip.open(path,"rt") as f:r=json.load(f)
    if r.get("schemaVersion")!=2 or r.get("season")!=2027 or r.get("policy")!=POLICY or path.name!=r.get("gameId","")+".json.gz":
        raise ValueError("Recovery schema/identity")
    amb=r.get("ambiguity")
    if not isinstance(amb,dict) or not set(amb)<=TYPES or any(type(v)!=int or v<=0 for v in amb.values()):
        raise ValueError("Recovery ambiguity schema")
    if amb and r.get("fullLineup") is not None:raise ValueError("Ambiguous full-lineup leakage")
    if bool(r.get("replay"))!=bool(r.get("positions")):raise ValueError("Recovery replay/clock mismatch")
    return r

def metric_input(r,metric):
    if metric not in REQUIRED:raise ValueError("Unknown metric")
    if not r.get("positions") or set(r["ambiguity"])&REQUIRED[metric]:return None
    x=r["replay"]
    if not x or not x.get("events") or not x.get("box") or not x.get("provisionalLineup"):raise ValueError("Missing replay evidence")
    return x["events"],x["box"],x["provisionalLineup"]
