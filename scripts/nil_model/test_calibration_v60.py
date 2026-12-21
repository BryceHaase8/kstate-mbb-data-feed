from unittest import TestCase
from calibration_v60 import design,project,np,pd,CTX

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

    def test_switch(self):
        from select_release import choose
        self.assertEqual(choose('v60','2026-12-21','2026-12-21','v55'),'v60')
        for prior,target in [('v55','v60'),('v60','v55')]:
            self.assertEqual(choose(target,'2026-12-22','2026-12-22',prior),prior)
            self.assertEqual(choose(target,'2026-12-22','2026-12-21',prior),target)
        with self.assertRaises(ValueError):
            choose('v60','2026-12-20','2026-12-21','v55')

    def test_repeated_and_delayed_game(self):
        from calibration_v60 import overlay
        x=pd.DataFrame([dict(active=True,source='v4',market=800000,stock=90000)],index=['1'])
        old={'byESPNId':{'1':{'value':75000,'v60GP':1}}}
        for seen,now,expected in [({1},{1},75000),({1},{1,2},800000),({1,2},{1,2},800000)]:
            row=dict(anchorType='FRESHMAN_HS',value=90000,status='UPDATED')
            overlay(x,{'byESPNId':{'1':row}},old,{'1':seen},{'1':now})
            self.assertEqual(row['value'],expected)
            row['value']=90000
            overlay(x,{'byESPNId':{'1':row}},old,{'1':seen},{'1':now},rebase=True)
            self.assertEqual(row['value'],800000)

if __name__=='__main__':
    import unittest
    unittest.main()
