"""National replay. Inputs stay local. Run with OPENBLAS_NUM_THREADS=1."""
import json
import sys
import numpy as np
import rim_defense_v01 as v
from rim_defense_review import review


def test(data,context):
    keys,names,logs,shots,qa = data
    assert len(set(keys))==len(keys)==5587 and set(context)==set(keys)
    assert qa['accepted']==len(np.unique(shots[:,1]))==1231
    assert len(shots)==144083 and shots[:,-2].sum()==43737
    assert np.all(shots[:,-1]<=shots[:,-2])
    assert np.all(np.diff(np.sort(shots[:,2:12],axis=1),axis=1)>0)
    teams = np.array([k.split(':')[1] for k in keys])
    for first in (2,7):
        assert np.all(teams[shots[:,first:first+5]]==teams[shots[:,first,None]])
    assert np.all(teams[shots[:,2]]!=teams[shots[:,7]])
    m = v.fit(data)
    early = keys,names,logs[logs[:,0]<=v.FREEZE],shots[shots[:,0]<=v.FREEZE],qa
    frozen = v.fit(early)
    for k in ('attempt','finish'):
        assert frozen[k][0]==m[k][0]
        np.testing.assert_allclose(frozen[k][1],m[k][1])
        assert m[k][1][0]>=0 and m[k][1][1]<=0 and m[k][1][2]>=0
    np.testing.assert_allclose(m['knots'],frozen['knots'])
    assert v.score(data,m,v.FREEZE)==v.score(early,frozen,v.FREEZE)
    day = 20261211
    p = v.score(data,m,day)
    assert len(p)==len(keys) and sum(r['rimAttempts'] for r in p)==5*43737
    assert sum(r['opponentFGA'] for r in p)==5*len(shots)
    for r in p:
        assert 0<=r['grade']<=100
        if r['evidence']=='population':
            assert r['grade']==55 and r['percentile'] is None
        else:
            assert 0<=r['percentile']<=100
    result = review(data,m,day,context)
    assert result['attempt']['shots']==36948 and result['finish']['shots']==11654
    assert sum(x[0] for x in result['bands'].values())==5*36948
    assert sum(r['highLimited'] for r in p)==result['highLimited']
    print(json.dumps(result,indent=2))
    print('Rim defense checks passed')


if __name__=='__main__':
    with open(sys.argv[2]) as src:
        test(v.load(sys.argv[1]),json.load(src))
