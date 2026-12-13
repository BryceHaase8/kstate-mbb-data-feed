"""Run with OPENBLAS_NUM_THREADS=1 on the same archive as Rim Protection."""
import sys
import numpy as np
import disruption_v01 as d
from disruption_review import review


def test(data):
    keys,names,logs,a,qa = data
    assert len(keys)==len(set(keys))==5587
    assert qa['accepted']==len(np.unique(a[:,1]))==1231
    assert len(a)==174763 and a[:,-2].sum()==30680
    assert np.all(np.diff(np.sort(a[:,2:12],axis=1),axis=1)>0)
    assert np.all(np.isin(a[:,-2],[0,1]))
    teams = np.array([k.split(':')[1] for k in keys])
    for j in (2,7):
        assert np.all(teams[a[:,j:j+5]]==teams[a[:,j,None]])
    assert np.all(teams[a[:,2]]!=teams[a[:,7]])
    m = d.fit(data)
    early = keys,names,logs[logs[:,0]<=d.FREEZE],a[a[:,0]<=d.FREEZE],qa
    fixed = d.fit(early)
    np.testing.assert_allclose(m['knots'],fixed['knots'])
    assert np.isfinite(m['priors']).all()
    for k,(_,penalty,b) in m['models'].items():
        assert fixed['models'][k][1]==penalty
        np.testing.assert_allclose(b,fixed['models'][k][2])
        assert b[0]>=0 and b[1]>=0 and b[2]<=0
    assert d.score(early,fixed,d.FREEZE)==d.score(data,m,d.FREEZE)
    day = 20261211
    rows = d.score(data,m,day)
    grades = d.staff_grades(rows)
    assert set(grades)==set(keys)
    assert all(type(g) is int and 0<=g<=100 for g in grades.values())
    assert sum(r['events'] for r in rows)==5*len(a)
    assert all(r['grade']==55 for r in rows if not r['minutes'] and not r['events'])
    results = review(data,m,day)
    assert results['games']==317 and results['events']==44775
    print(results)
    print('Disruption replay and grade-only output passed')


if __name__=='__main__':
    test(d.load(sys.argv[1]))
