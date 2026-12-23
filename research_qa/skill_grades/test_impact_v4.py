import unittest
from impact_v4 import pd,margin,context,games,stats

class Checks(unittest.TestCase):
    def test_margin(self):
        self.assertEqual(margin(pd.Series([107,99],index=['a','a'])).tolist(),[8,-8])

    def test_symmetry(self):
        g=pd.DataFrame({'team':['a','b'],'opponent':['b','a'],'eff':[110,90],'home':[0,0]})
        v=context(g)
        self.assertGreater(v.at['a','off'],0)
        self.assertGreater(v.at['a','defense'],0)
        self.assertAlmostEqual(v.off.sum(),0)

    def test_unpaired_or_bad_box(self):
        a=dict.fromkeys(stats,0)
        a.update(gameId='a',date='2025-12-01',homeAway='home',minutes=200,fga=60,team='a',opponent='b',teamScore=75,opponentScore=66,pts=75)
        b=dict(a,team='b',opponent='a',teamScore=66,opponentScore=75,pts=66,homeAway='away')
        self.assertEqual(len(games(pd.DataFrame([a,b]))),2)
        self.assertTrue(games(pd.DataFrame([a])).empty)
        self.assertTrue(games(pd.DataFrame([a,dict(b,pts=64)])).empty)
