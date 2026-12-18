"""Exercise publishing guards using two successive private replay folders."""
from profile_publish import check,load,restore
from copy import deepcopy
from pathlib import Path
import sys

def test(d):
    base=load(d/'grades.json')
    public=load(d/'release.json')
    check(public,base)
    raw=load(d/'release.json.private')
    assert restore(deepcopy(raw),public)==raw
    for case in ['field','roster','date','season','version','traits','role','position']:
        batch=deepcopy(public)
        row=next(iter(batch['players'].values()))
        if case=='field':row['private']=0
        if case=='roster':batch['players'].popitem()
        if case=='date':batch['through']='1999-01-01'
        if case=='season':batch['season']=2026
        if case=='version':batch['version']=1
        if case=='traits':row['traits']=['Repeated']*2
        if case=='role':row['archetype']='<script> test'
        if case=='position':row['position']='Unknown'
        try:check(batch,base)
        except ValueError:continue
        raise AssertionError(case)
    print('PASS initial state and eight rejected input cases')

if __name__=='__main__':test(Path(sys.argv[1]))
