from unittest import TestCase
from impact_offense import adjust, features, np, pd


class OffenseTests(TestCase):
    def test_zero_residual(self):
        a = np.eye(3)
        base = np.array([[1.,2.,3.],[3.,1.,1.]])
        delta = adjust(a,a,base[0]-base[1],np.ones(3),a,base)
        np.testing.assert_allclose(delta,0)

    def test_overlapping_reports_and_missing_athlete(self):
        ids = pd.Index(['a','b','c'])
        rows = pd.DataFrame([(i,k,'x',10,1.,20.,10.) for i in ids[:2]
                             for k in 'drive pick iso cut screen open spot'.split()],
                            columns='id role team n value two three'.split())
        groups = features(rows,ids,pd.Series(100,index=ids),pd.Series('G',index=ids))
        self.assertEqual(groups['creation'].shape,(3,3))
        self.assertTrue((groups['creation'].loc['a']==.05).all())
        self.assertTrue((groups['full'].loc['c']==0).all())
        self.assertTrue((groups['passing']==0).all().all())
