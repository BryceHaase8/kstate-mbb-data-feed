from unittest import TestCase
from impact_current import smooth,np,center


class CurrentTests(TestCase):
    def test_leave_self_out(self):
        m = np.array([10.,30.,30.,100.,300.])
        raw = np.array([[6.,1.,3.,-2.,4.],[-4.,2.,6.,1.,5.]])
        w = np.exp(-np.abs(m[:,None]-m)/40)
        np.fill_diagonal(w,0.)
        peer = raw@w/np.maximum(1,w.sum(0))
        excess = np.sign(raw-peer)*np.maximum(0,np.abs(raw-peer)-1)
        want = center(raw-excess/(1+(m/120)**2),m)
        np.testing.assert_allclose(smooth(raw,m,120,1),want)

    def test_order_and_center(self):
        m = np.array([400.,22.,20.,100.])
        x = np.array([[3.,-13.,0.,1.],[1.,3.,-1.,0.]])
        out = smooth(x,m,120,1)
        np.testing.assert_allclose(out@m,0,atol=1e-9)
        np.testing.assert_allclose(out[:,::-1],smooth(x[:,::-1],m[::-1],120,1))

    def test_agreement_inside_band(self):
        m = np.array([30.,50.,300.])
        x = np.array([[.2,.1,.3],[.2,.1,0.]])
        np.testing.assert_allclose(smooth(x,m,120,1),center(x,m))
