from unittest import TestCase
from impact_transfer import outcomes,assign,evaluate,project,ROLE,TARGETS,fit,predict,np,pd


class TransferTests(TestCase):
    def test_nonappearance(self):
        x = pd.DataFrame(dict(season=2025,team='A',gameId=['1','1','2'],
                              id=['a','b','b'],minutes=20,pts=8))
        for k in 'fgm fga fta ftm oreb dreb stl ast blk pf tov'.split():
            x[k] = 0
        y = outcomes(x)
        self.assertEqual(y.minutes.a,10)
        self.assertEqual(y.points.b,8)

    def test_destination_only_changes_context(self):
        f = pd.DataFrame(dict(schedule=[3.],origin=[1.]))
        r = pd.Series({'A':8.,'B':2.})
        a,b = [assign(f,r,k) for k in r.index]
        self.assertEqual(a.opponentGap.iloc[0]-b.opponentGap.iloc[0],6)
        self.assertTrue(a.origin.equals(b.origin))

    def test_overlap_rejected(self):
        x = pd.DataFrame(dict(year=[2026],season=[2026]))
        with self.assertRaises(ValueError):
            evaluate(x,x)
        with self.assertRaises(ValueError):
            project(x,x,'A')

    def test_target_blind_prediction(self):
        z = pd.DataFrame(np.arange(6*len(ROLE)).reshape(6,-1),columns=ROLE)
        for k in TARGETS:
            z[k] = np.arange(6)*11
        model = fit(z,ROLE)
        a = predict(model,z,ROLE)
        b = predict(model,z[ROLE],ROLE)
        self.assertTrue(a.equals(b))
        self.assertTrue(a.minutes.between(0,40).all())
