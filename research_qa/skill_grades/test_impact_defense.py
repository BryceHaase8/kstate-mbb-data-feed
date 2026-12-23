from unittest import TestCase
from impact_defense import np,pd,shrink,difficulty,residual_usage

class DefenseTests(TestCase):
    def test_small_samples(self):
        n=pd.Series([1,100,50,50])
        v=pd.Series([1.,1.,0.,np.nan])
        s=shrink(n,v,pd.Series(['x']*4))
        self.assertLess(s[0],s[1])
        self.assertEqual(s[3],0)
        self.assertLess(s[2],0)

    def test_uniform_opponent(self):
        a=np.array([[.5,-.5],[-.5,.5]])
        from scipy.sparse import csr_matrix
        np.testing.assert_allclose(difficulty(csr_matrix(a),csr_matrix(a),np.ones(2),np.ones(2)),0)

    def test_workload(self):
        m=pd.Series([40,80,160,180,200,220])
        g=pd.Series(['G']*3+['C']*3)
        u=pd.DataFrame(dict(drive=m/(m+100)))
        np.testing.assert_allclose(residual_usage(u,m,g),0,atol=1e-9)
