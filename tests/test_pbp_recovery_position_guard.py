import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pbp_position_guard import valid,retain
def row(total,box,games):
    return [[total,0,0,0,0],total,box,games,1.0]
class TestPositionGuard(unittest.TestCase):
    def test_missing_expansion_preserves_exact(self):
        old={"a":row(20,20,1)}
        new,held=retain(old,{},3)
        self.assertEqual(new,old);self.assertEqual(held,{"a":"expanded_aggregate_missing"})
    def test_valid_growth(self):
        old={"a":row(20,20,1)}
        cand={"a":row(39,40,2),"b":row(15,15,1)}
        self.assertEqual(retain(old,cand,3),(cand,{}))
    def test_invalid_expansion(self):
        old={"a":row(20,20,1)}
        self.assertEqual(retain(old,{"a":row(44,40,2)},3)[0],old)
    def test_regressed_role_minutes(self):
        old={"a":row(20,20,1)}
        cand={"a":[[10,20,0,0,0],30,30,2,1.0]}
        self.assertEqual(retain(old,cand,3)[1],{"a":"expanded_coverage_regressed"})
    def test_bad_baseline_fail_closed(self):
        with self.assertRaises(ValueError):retain({"a":row(40,20,1)},{},3)
    def test_bad_new_player_fail_closed(self):
        with self.assertRaises(ValueError):retain({},{"b":row(40,20,1)},3)
    def test_reject_bad_fields(self):
        for bad in [row(9,9,1),row(12,12,4),[[2,0,0,0,0],20,20,1,1],row(float("nan"),20,1)]:
            self.assertFalse(valid(bad,3))
if __name__=="__main__":unittest.main()
