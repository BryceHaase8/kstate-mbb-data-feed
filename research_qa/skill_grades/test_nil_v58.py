from unittest import TestCase
from nil_v58 import pd,np,normalize,regress

class TestValues(TestCase):
    def test_balance(self):
        for direction in [-1,1]:
            a=pd.DataFrame({'stock':[100000]*4,'market':100000+direction*np.array([101,202,-90,0])},index=list('abcd'))
            keep=a.index!='d'
            x=normalize(a,keep)
            self.assertEqual(x.sum(),400000)
            self.assertEqual(x['d'],100000)
            self.assertTrue(x.equals(normalize(a.iloc[::-1],keep[::-1]).sort_index()))
            self.assertTrue(((x-a.stock)*(a.market-a.stock)>=0).all())

    def test_no_activity(self):
        a=pd.DataFrame({'stock':[50000,100000],'market':[200000,300000]})
        self.assertTrue(normalize(a,a.stock<1).equals(a.stock))

    def test_shooting(self):
        a=pd.DataFrame({'gp':[10]*3,'availability':[1]*3,'three':[0,.1,4],'att':[0,.1,10],
                        'pts':[2,5,20],'fg':[1,2,7],'production':[2,3,15],'fga':[2,5,14],
                        'fta':[0,0,2],'minutes':[100,100,300]})
        x=regress(a)
        self.assertEqual(x.three.iloc[0],0)
        self.assertLess(x.posterior.iloc[1],.45)
        self.assertTrue(np.isfinite(x.to_numpy()).all())
