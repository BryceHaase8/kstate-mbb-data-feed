from unittest import TestCase
from impact_destination import np,pd,slots,scenario,STYLE,ROLE,calibrated,forecast


class DestinationChecks(TestCase):
    def test_capacity(self):
        self.assertEqual(slots(pd.Series([40,40,40,40,25])),15)
        for x in [pd.Series([41]),pd.Series([-1]),pd.Series([40]*6),
                  pd.Series([30,30],index=['a','a']),pd.Series([np.nan])]:
            with self.assertRaises(ValueError):
                slots(x)

    def test_no_self_competition(self):
        f = pd.DataFrame({'src':['x','y','y'],'sourceLoad':[20.,15.,20.],
                          'sourceShots':[12.,6.,9.]},index=['a','b','c'])
        for k in STYLE:
            f[k] = [1.,1.,1.]
        result = scenario(f,'x',pd.Series({'a':20.,'b':15.}))
        self.assertEqual(list(result.index),['c'])
        self.assertEqual(result.overlap.c,35)
        self.assertEqual(result.scoringLoad.c,18)

    def test_no_future_outcomes(self):
        x = pd.DataFrame(np.ones((6,len(ROLE))),columns=ROLE)
        x['year'] = 2026
        with self.assertRaises(ValueError):
            calibrated(x,x,ROLE)
        x['off'],x['defense'] = 3.,-1.
        pred = forecast(x,x[ROLE],ROLE)
        np.testing.assert_allclose(pred.total,2)
