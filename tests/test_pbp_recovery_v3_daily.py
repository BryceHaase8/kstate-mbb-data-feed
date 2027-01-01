import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import numpy as np
from pbp_v3 import prior
from pbp_v3.daily import append_rows
from pbp_v3_overlay import prepare
class DailyV3(unittest.TestCase):
    def test_empty_events_keep_v2(self):
        data=(["1:2"],{},np.zeros((0,5)),np.zeros((0,14)),{})
        self.assertIs(append_rows(data,[]),data)
    def test_empty_exact_decisions(self):
        a=np.array([[20261230,0,1,2,3]],float)
        b=prior.augment(["1:2"],[],a,[],{},20261230)
        c,q=prior.guard_minutes(["1:2"],a,b,np.array([1.]),20261230)
        self.assertTrue(np.array_equal(a,c))
        self.assertEqual(q["acceptedDecisionPlayerGames"],0)
    def test_overlay_preserves_bootstrap(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"possession_daily.py"
            p.write_text("def f():\n        b=Model(keys,logs,games,history,board_data,prior,ctx)\n")
            prepare(p.parent,"possession")
            s=p.read_text()
            self.assertIn("if not reference:",s)
            self.assertIn("b=Model(keys,logs,games,history,board_data,prior,ctx)",s)
            compile(s,str(p),"exec")
    def test_overlay_fails_closed_if_pinned_code_changed(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"possession_daily.py";p.write_text("other")
            with self.assertRaises(ValueError):prepare(p.parent,"possession")
if __name__=="__main__":unittest.main()
