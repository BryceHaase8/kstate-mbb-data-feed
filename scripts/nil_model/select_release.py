"""Choose the current quote method independently of the frozen transition snapshot."""
import json
import sys
from pathlib import Path

def choose(target,day,last,prior):
    if target not in ('v55','v60') or day<last:
        raise ValueError('Invalid release request or stale day')
    if prior not in ('v55','v60'):
        raise ValueError('Unknown prior release')
    if day==last=='2026-12-21' and prior=='v55' and target=='v60':
        return target
    return prior if day==last else target

if __name__=='__main__':
    d,public=map(Path,sys.argv[1:3])
    name='nil_estimation_model_2027.json'
    new=json.loads((d/name).read_text())
    old=json.loads((public/name).read_text())
    last=json.loads((public/'stock_watch/manifest_2027.json').read_text())['latestDate']
    print(choose(sys.argv[3],new['generatedAt'][:10],last,old['release'].split('-')[-1]))
