from unittest import TestCase
from nil_v60 import design,project,np,pd,CTX

class TestV60(TestCase):
    def test_reliability(self):
        x=pd.DataFrame([{c:1. for c in 'mpg start pts ast reb to fga fta att production ts per40 availability blk stl orb three'.split()+CTX}]*2)
        x['gp']=[12,13]
        x['minutes']=180
        z=design(x,dict.fromkeys(['blk','stl','orb','three'],.1))
        self.assertNotIn('gp',z)
        self.assertTrue(z.iloc[0].equals(z.iloc[1]))
        self.assertAlmostEqual(z.blk.iloc[0],.55)

    def test_protected_and_breakout(self):
        x=pd.DataFrame(dict(source=['v4','protected','provisional','legacy','v4'],
            group=['other']*3+['provisional','other'],active=[True]*4+[False],
            opening=50000,history=np.nan,reliability=0,role='up',production=10,
            old_production=1,minutes=255,proven=False,stock=70000))
        y=project(x,2000000,0)
        self.assertAlmostEqual(y.weight.iloc[0],.85)
        self.assertGreater(y.market.iloc[0],570000)
        self.assertTrue((y.market.iloc[1:]==70000).all())

    def test_missing(self):
        with self.assertRaisesRegex(ValueError,'Missing prediction'):
            project(pd.DataFrame(dict(source=['v4'],group=['other'],active=[True])),np.nan,0)
