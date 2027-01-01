import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import numpy as np
import phase2
from test_phase1 import event
from test_phase2 import fixture
from possession_audit import scoring_ledger,decision_bounds,game_totals
class PossessionAudit(unittest.TestCase):
    def test_late_feasible_order(self):
        b,ids,es=fixture()
        teams,early,amb,m=phase2.enumerate_events(es,b)
        teams,late,amb2,m2=phase2.enumerate_events(es,b,prefer_late=True)
        self.assertEqual((amb,m),(amb2,m2))
        self.assertNotEqual([x for x,_ in early],[x for x,_ in late])
    def test_scoring_conservation(self):
        b,ids,es=fixture();teams,e,a,m=phase2.enumerate_events(es,b)
        t=np.array([[0,2,0,0,0],[0,0,0,0,0]])
        fixed,unknown,n=scoring_ledger(e,teams,t)
        self.assertEqual((fixed[0,1],unknown[0,1],n),(1,1,1))
        t[0,1]=3
        with self.assertRaises(ValueError):scoring_ledger(e,teams,t)
    def test_decision_bounds(self):
        b,ids,es=fixture()
        es[1]=event("15:00","Defensive Rebound","D defensive rebound",team="2",a="6")
        teams,e,a,m=phase2.enumerate_events(es,b)
        lo,hi,tot=decision_bounds(e,teams,b)
        self.assertEqual((lo["1","off"],hi["1","off"]),(0,1))
        self.assertEqual((lo["2","off"],hi["2","off"]),(1,1))
        self.assertEqual((lo["6","def"],hi["6","def"]),(1,1))
        self.assertEqual(tot,{"off":5,"def":5})
    def test_team_rebound_counts_as_decision(self):
        b,ids,es=fixture()
        es[1]=event("15:00","Defensive Rebound","Team defensive rebound",team="2")
        teams,e,a,m=phase2.enumerate_events(es,b)
        lo,hi,tot=decision_bounds(e,teams,b)
        self.assertEqual(tot,{"off":5,"def":5})
    def test_official_totals(self):
        g=[0]*25;g[6]=g[10]=2;g[18]=1
        self.assertEqual(game_totals({("1","1"):g,("6","2"):g},["1","2"]).tolist(),[[2,1,0,0,0],[2,1,0,0,0]])
        g[10]=1
        with self.assertRaises(ValueError):game_totals({("1","1"):g,("6","2"):g},["1","2"])
if __name__=="__main__":unittest.main()
