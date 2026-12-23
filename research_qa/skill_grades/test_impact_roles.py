from unittest import TestCase
from impact_roles import pd,np,context,roles,history,STATS


class RoleChecks(TestCase):
    def test_assignment_mix(self):
        u = pd.DataFrame([[0.,0.,0.],[1.,0.,0.]],columns=['guard','wing','big'])
        mix = roles(u,pd.Series(['C','C']),pd.Series([0.,400.]))
        np.testing.assert_allclose(mix.sum(axis=1),1)
        self.assertGreater(mix.point[1],mix.point[0])
        self.assertGreater(mix.interior[0],mix.interior[1])

    def test_teammates_exclude_self(self):
        ids = pd.Index(list('abcdefghij'))
        g = pd.DataFrame(dict(gameId=['1'],teamId=['x'],poss=[120.],
                              o=[list('abcde')],d=[list('fghij')]))
        base = np.ones((2,10))
        base[1,5] = 10
        c = context(g,ids,base)
        self.assertEqual(c.help.f,2)
        self.assertEqual(c.lineup.f,0)
        self.assertEqual(c.schedule.f,2.5)

    def test_role_change_discounts_prior(self):
        def frame(m,n):
            return pd.DataFrame(dict(id=['a','b'],minutes=m,**{k:n for k in STATS}))
        box = frame([20,20],[0,0])
        prior = pd.concat([frame([20,40],[1,2])]*30)
        h = history(box,prior,pd.Index(['a','b','c']))
        self.assertGreater(h.stl.a,h.stl.b)
        self.assertEqual(h.stl.c,0)
