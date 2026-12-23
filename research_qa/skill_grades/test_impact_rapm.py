from unittest import TestCase
from impact_rapm import center, posterior, sparse, np


class RapmTests(TestCase):
    def test_conjugate_update_and_unseen(self):
        x = sparse.csr_matrix([[1.,0.]])
        got = posterior(x,np.array([6.]),np.array([3.]),np.array([2.,7.]),1.)
        np.testing.assert_allclose(got,[5.,7.])

    def test_defense_sign(self):
        x = sparse.csr_matrix([[-1.]])
        got = posterior(x,np.array([-4.]),np.ones(1),np.zeros(1),1.)
        self.assertGreater(got[0],0)

    def test_center(self):
        m = np.array([20.,80.])
        z = np.array([[4.,1.],[1.,-2.]])
        centered = center(z,m)
        np.testing.assert_allclose(centered@m,0,atol=1e-10)
        np.testing.assert_allclose(np.diff(centered),np.diff(z))
