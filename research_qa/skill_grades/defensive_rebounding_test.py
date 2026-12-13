"""National replay on private ESPN archive. No staff-facing diagnostic fields."""
import sys
import numpy as np
import defensive_rebounding_v01 as d
from defensive_rebounding_review import review
from offensive_rebounding_v01 import FREEZE,totals


def cross_check(data,offense):
    assert data[0]==offense[0]
    games = np.intersect1d(data[3][:,1],offense[3][:,1])
    x,y = [z[3][np.isin(z[3][:,1],games)] for z in (data,offense)]
    assert len(games)==1159 and len(x)==73581
    np.testing.assert_array_equal(x[:,:2],y[:,:2])
    np.testing.assert_array_equal(x[:,2:7],y[:,7:12])
    np.testing.assert_array_equal(x[:,7:12],y[:,2:7])
    np.testing.assert_array_equal(x[:,-1],y[:,-1])
    assert np.all(x[:,-2]+y[:,-2]==1)


def test(data,roles):
    keys,names,logs,a,qa = data
    day = 20261211
    assert len(set(keys))==len(keys)==5587
    assert qa['retained']==len(np.unique(a[:,1]))==1161
    assert len(a)==73697 and a[:,-2].sum()==51665
    assert np.all(np.diff(np.sort(a[:,2:12],axis=1),axis=1)>0)
    teams = np.array([k.split(':')[1] for k in keys])
    for start,won in [(2,1),(7,0)]:
        assert np.all(teams[a[:,start:start+5]]==teams[a[:,start,None]])
        e = a[a[:,-2]==won]
        assert np.all((e[:,start:start+5]==e[:,[-1]]).sum(1)==1)
    assert np.all(teams[a[:,2]]!=teams[a[:,7]])
    t = totals(data,day)
    assert t['chances'].sum()==5*len(a) and t['wins'].sum()==51665
    np.testing.assert_array_equal(t['boards'],t['wins']+t['extraWins'])
    m = d.fit(data)
    early = keys,names,logs[logs[:,0]<=FREEZE],a[a[:,0]<=FREEZE],qa
    frozen = d.fit(early)
    assert m['base']==frozen['base']
    assert d.score(data,m,FREEZE)==d.score(early,frozen,FREEZE)
    for k,(_,penalty,b) in m['models'].items():
        assert frozen['models'][k][1]==penalty
        np.testing.assert_allclose(b,frozen['models'][k][2])
    try:
        d.score(data,dict(m,skill='oreb'),day)
    except ValueError:
        pass
    else:
        raise AssertionError('Wrong model accepted')
    rows = d.score(data,m,day)
    scores = d.staff_grades(rows)
    assert set(scores)==set(keys) and all(type(g) is int and 0<=g<=100 for g in scores.values())
    assert all(r['grade']==55 for r in rows if not r['minutes'] and not r['chances'])
    def value(n,y):
        return d.shared.centered(dict(chances=n,wins=y,extraMin=0,extraWins=0),m['base'])
    assert value(100,0)<value(10,0)<value(0,0)<value(10,2)<value(100,20)
    assert value(40,6)>value(40,5)>value(60,5)
    r = review(data,m,day,roles)
    assert r['games']==303 and r['events']==19213 and r['dreb']==13561
    assert sum(x[0] for x in r['groups'].values())==5*r['events']
    print(r)
    print('Defensive rebound replay and grade-only output passed')


if __name__=='__main__':
    archive = sys.argv[1]
    data = d.load(archive)
    test(data,d.roles(archive,data,FREEZE))
    cross_check(data,d.shared.load(archive))
