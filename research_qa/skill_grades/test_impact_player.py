from unittest import TestCase
from impact_player import design,split_total,pd,np

class PlayerTests(TestCase):
    def test_split(self):
        total=np.array([-3.,0.,4.])
        a,b=split_total(total,np.ones(3),np.zeros(3))
        np.testing.assert_allclose(a+b,total)
        self.assertTrue((a>b).all())

    def test_group_weights(self):
        g=pd.DataFrame(dict(gameId=['a','a','b'],teamId=['t']*3,poss=[2.,8.,5.],
                            pts=[4.,6.,7.],o=[list('12345'),list('12346'),list('12346')],
                            d=[list('abcde')]*3))
        a,b,y,w=design(g,pd.Index(list('123456abcde')))
        np.testing.assert_allclose(a.T@w,0,atol=1e-10)
        np.testing.assert_allclose(b.toarray(),0,atol=1e-10)
        np.testing.assert_allclose(y,[100,-25,0])
        self.assertEqual(a[2].nnz,0)
