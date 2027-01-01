import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import numpy as np
from partial_boards import opportunity_bounds,replace_fallback,dated_rows
from test_phase2 import fixture
from test_phase1 import event
from phase2 import enumerate_events,event_rows
class PartialBoard(unittest.TestCase):
    def test_multiple_events_share_game_date(self):
        rows=[[1,2],[3,4],[5,6]]
        logs={"a":[0,0,"2026-12-30"],"b":[0,0,"2026-12-30"]}
        self.assertEqual(dated_rows("101",rows,logs),[[20261230,101,1,2],[20261230,101,3,4],[20261230,101,5,6]])
        with self.assertRaises(AssertionError):dated_rows("101",rows,{})
        logs["b"][2]="2026-12-29"
        with self.assertRaises(AssertionError):dated_rows("101",rows,logs)
    def test_bounds(self):
        b,ids,es=fixture()
        es[1]=event("15:00","Defensive Rebound","D defensive rebound",team="2",a="6")
        teams,e,amb,m=enumerate_events(es,b)
        allr,kept,dropped=event_rows(e,teams,b,ids,"halfcourt","oreb")
        lo,hi,n,u=opportunity_bounds(e,teams,b,ids,"halfcourt","oreb",allr)
        self.assertEqual((n,u),(1,1))
        self.assertEqual((lo[ids["2:1"]],hi[ids["2:1"]]),(1,1))
        self.assertEqual((lo[ids["1:1"]],hi[ids["1:1"]]),(0,1))
        self.assertEqual((lo[ids["11:1"]],hi[ids["11:1"]]),(0,1))
    def setUp(self):
        self.data=(["1:1","2:1"],[],np.array([[20261230,0,10,2,101],[20261230,1,12,3,101]]),np.empty((0,14),dtype=int),{})
        self.t=dict(chances=np.array([20.,30.]),wins=np.array([5.,6.]),extraMin=np.array([10.,12.]),extraWins=np.array([2.,3.]),minutes=np.array([30.,40.]),boards=np.array([7.,9.]))
        self.r={(101,0):(20261230,10.,2,8,8),(101,1):(20261230,12.,3,9,10)}
    def test_exact_retains_uncertainty_fallback(self):
        t,s=replace_fallback(self.data,self.t,self.r,"exact",20261230)
        self.assertEqual(s["playerGames"],1)
        self.assertEqual(t["chances"].tolist(),[28.,30.])
        self.assertEqual(t["extraWins"].tolist(),[0.,3.])
        self.assertEqual((t["wins"]+t["extraWins"]).tolist(),[7.,9.])
    def test_bounds_replace_once(self):
        a,_=replace_fallback(self.data,self.t,self.r,"lower",20261230)
        b,_=replace_fallback(self.data,self.t,self.r,"upper",20261230)
        self.assertEqual(a["chances"].tolist(),[28.,39.])
        self.assertEqual(b["chances"].tolist(),[28.,40.])
        self.assertEqual(b["extraMin"].tolist(),[0.,0.])
        self.assertEqual(b["wins"].tolist(),[7.,9.])
    def test_mismatched_box(self):
        self.r[(101,0)]=(20261230,11.,2,8,8)
        with self.assertRaises(AssertionError):replace_fallback(self.data,self.t,self.r,"exact",20261230)
    def test_impossible_wins(self):
        self.r[(101,0)]=(20261230,10.,2,1,8)
        with self.assertRaises(AssertionError):replace_fallback(self.data,self.t,self.r,"lower",20261230)
    def test_duplicate_verified_game(self):
        d=(*self.data[:3],np.array([[20261230,101,*([0]*12)]]),{})
        with self.assertRaises(AssertionError):replace_fallback(d,self.t,self.r,"exact",20261230)
if __name__=="__main__":unittest.main()
