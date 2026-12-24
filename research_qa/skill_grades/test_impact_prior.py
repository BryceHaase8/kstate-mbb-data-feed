from unittest import TestCase
from impact_current import np,pd,role_change,SCALE


class PriorTests(TestCase):
    def test_gate_and_taper(self):
        x=pd.DataFrame(dict(provisional=[True]*6+[False],mpg=[6,10,14,18,9,9,9],
                            old=[3,3,3,3,-1,3,3],clean=[1,1,1,1,1,4,1],val=3))
        np.testing.assert_allclose(role_change(x)/SCALE,[-1,-1,-.5,0,0,0,0])

    def test_unchanged_without_history(self):
        x=pd.DataFrame(dict(provisional=[False],mpg=[2],old=[np.nan],clean=[0],val=[5]))
        self.assertEqual(role_change(x)[0],0)
