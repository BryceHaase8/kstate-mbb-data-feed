"""Private replay using the ESPN archive and a separate Synergy context file."""
import json
import sys
import numpy as np
import offensive_rebounding_v01 as v
from offensive_rebounding_review import review


def test(data,context):
    keys,names,l,a,qa = data
    assert len(keys)==len(set(keys))==5587 and set(context)<=set(keys)
    assert qa['retained']==len(np.unique(a[:,1]))==1167
    assert len(a)==74080 and a[:,-2].sum()==22157
    assert np.all(np.diff(np.sort(a[:,2:12],axis=1),axis=1)>0)
    teams = np.array([k.split(':')[1] for k in keys])
    for j,won in [(2,1),(7,0)]:
        assert np.all(teams[a[:,j:j+5]]==teams[a[:,j,None]])
        e = a[a[:,-2]==won]
        assert np.all((e[:,j:j+5]==e[:,[-1]]).sum(1)==1)
    assert np.all(teams[a[:,2]]!=teams[a[:,7]])
    day = 20261211
    t = v.totals(data,day)
    assert np.array_equal(t['boards'],t['wins']+t['extraWins'])
    assert t['chances'].sum()==5*len(a) and t['wins'].sum()==22157
    m = v.fit(data)
    early = keys,names,l[l[:,0]<=v.FREEZE],a[a[:,0]<=v.FREEZE],qa
    fixed = v.fit(early)
    assert fixed['base']==m['base']
    assert v.score(early,fixed,v.FREEZE)==v.score(data,m,v.FREEZE)
    for k,(_,penalty,b) in m['models'].items():
        assert fixed['models'][k][1]==penalty
        np.testing.assert_allclose(b,fixed['models'][k][2])
    rows = v.score(data,m,day)
    grades = v.staff_grades(rows)
    assert set(grades)==set(keys)
    assert all(type(g) is int and 0<=g<=100 for g in grades.values())
    assert all(r['grade']==55 for r in rows if not r['minutes'] and not r['chances'])
    def value(n,y):
        return v.centered(dict(chances=n,wins=y,extraMin=0,extraWins=0),m['base'])
    assert value(200,0)<value(10,0)<value(0,0)<value(10,1)<value(100,10)
    assert value(20,3)>value(20,2)>value(40,2)
    r = review(data,m,day,context)
    assert sum(g[0] for g in r['groups'].values())==5*r['events']
    print(r)
    print('Offensive rebound replay and grade-only output passed')


if __name__=='__main__':
    with open(sys.argv[2]) as src:
        test(v.load(sys.argv[1]),json.load(src))
