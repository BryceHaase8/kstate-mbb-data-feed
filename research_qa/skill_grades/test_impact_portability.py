from unittest import TestCase
from impact_portability import changes,rotation,np


class PortabilityTests(TestCase):
    def test_future_does_not_change_forecast(self):
        m = np.array([[40.,160.]]*4+[[0.,200.],[0.,200.]])
        v = np.array([6.,0.])
        before = changes(m,v)
        m[-1] = [40.,160.]
        after = changes(m,v)
        np.testing.assert_allclose(before[:3],after[:3])
        self.assertEqual(before[3],1)
        self.assertEqual(after[3],0)
        self.assertLess(before[1],0)

    def test_low_minutes_no_flag(self):
        m = np.array([[10.,190.]]*4+[[0.,200.],[0.,200.]])
        self.assertEqual(changes(m,np.array([8.,0.]))[2],0)

    def test_five_slots(self):
        self.assertAlmostEqual(rotation(np.array([40.,160.]),np.array([5.,0.])),5.)
