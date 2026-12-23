from unittest import TestCase
from impact_teams import aggregate,forecast,pd,np


class TeamTests(TestCase):
    def test_rotation_sums_five_slots(self):
        data = pd.DataFrame({'team':['A','A'],'minutes':[30.,170.]})
        for k in ['siteO','siteD','contextO','contextD','excess']:
            data[k] = [4.,0.]
        self.assertAlmostEqual(aggregate(data,['team']).contextO.A,3.)
        data.minutes *= 1.125
        self.assertAlmostEqual(aggregate(data,['team']).contextO.A,3.)

    def test_unknown_minutes_neutral(self):
        data = pd.DataFrame({'team':['A','A'],'minutes':[40.,160.]})
        for k in ['siteO','siteD','contextO','contextD','excess']:
            data[k] = [2.,np.nan]
        self.assertAlmostEqual(aggregate(data,['team']).contextD.A,2.)

    def test_paired_margins_and_venue(self):
        g = pd.DataFrame(dict(gameId=['a','b','a','b'],meanEff=100.,
                              venue=[1.5,0.,-1.5,0.],adj=[3.,1.,-1.,1.]))
        eff,margin = forecast(g,'adj',2.)
        np.testing.assert_allclose(eff,[107.5,102,96.5,102])
        np.testing.assert_allclose(margin,[11.,0.,-11.,0.])
