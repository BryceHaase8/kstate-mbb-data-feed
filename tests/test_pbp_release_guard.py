import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pbp_release_guard import hold_if_regressed,transition,REQUIRED_PINS
from copy import deepcopy
class ReleaseGuard(unittest.TestCase):
    def setUp(self):
        self.old={"strict":{"1":{"shots":"a","lineup":None}},"recovered":{"2":"b"},"counts":{"shots":10,"onoff":8,"positions":9}}
        self.pins={k:"a"*40 for k in REQUIRED_PINS}
        self.m={"parent":None,"sequence":1,"revision":"r1","through":"2026-12-28","pins":self.pins}
    def test_future_addition(self):
        n=deepcopy(self.old);n["strict"]["1"]["lineup"]="c";n["recovered"]["3"]="d";n["counts"]["shots"]=11
        hold_if_regressed(self.old,n)
    def test_strict_loss(self):
        n=deepcopy(self.old);n["strict"]["1"]["shots"]=None
        with self.assertRaises(ValueError):hold_if_regressed(self.old,n)
    def test_sidecar_loss(self):
        n=deepcopy(self.old);n["recovered"]={}
        with self.assertRaises(ValueError):hold_if_regressed(self.old,n)
    def test_sidecar_changed(self):
        n=deepcopy(self.old);n["recovered"]["2"]="c"
        with self.assertRaises(ValueError):hold_if_regressed(self.old,n)
    def test_game_count_loss(self):
        n=deepcopy(self.old);n["counts"]["positions"]=8
        with self.assertRaises(ValueError):hold_if_regressed(self.old,n)
    def test_new_day(self):
        transition(self.m,dict(self.m,parent="r1",sequence=2,revision="r2",through="2026-12-29"),self.pins)
    def test_date_rollback(self):
        with self.assertRaises(ValueError):transition(self.m,dict(self.m,parent="r1",sequence=2,revision="r2",through="2026-12-27"),self.pins,True)
    def test_same_day(self):
        n=dict(self.m,parent="r1",sequence=2,revision="r2")
        with self.assertRaises(ValueError):transition(self.m,n,self.pins)
        transition(self.m,n,self.pins,True)
    def test_wrong_parent(self):
        with self.assertRaises(ValueError):transition(self.m,dict(self.m,parent="stale",sequence=2,revision="r2"),self.pins,True)
    def test_pins(self):
        with self.assertRaises(ValueError):transition(self.m,self.m,dict(self.pins,espn="b"*40),True)
    def test_bootstrap(self):
        with self.assertRaises(ValueError):transition(None,self.m,self.pins)
        transition(None,self.m,self.pins,True)
if __name__=="__main__":unittest.main()
