import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import numpy as np
from legacy_reconcile import reconcile,reason
class LegacyReconcile(unittest.TestCase):
    def setUp(self):
        self.day=20261230
        self.keys=["1:1","2:2"]
        self.rows=[("10","1:1",self.day,1,2,3,"strict"),("11","1:1",self.day,12,8,9,"recovered"),("11","2:2",self.day,20,11,12,"strict")]
        self.decisions=np.array([[self.day,0,1,2,3],[self.day,0,12,8,9],[self.day,1,20,11,12]],float)
        self.official={("11","1:1"):(self.day,12),("11","2:2"):(self.day,20),("10","2:2"):(self.day,10)}
        self.raw={"10":{"1":{"team":"1","minutes":1}}}
    def run_case(self):
        return reconcile(self.keys,self.decisions,self.rows,self.official,self.raw,self.day)
    def test_missing_player_held_whole(self):
        a,q=self.run_case()
        self.assertTrue(np.array_equal(a,self.decisions[1:]))
        self.assertEqual(q["classification"]["official_player_missing"],1)
        self.assertEqual(q["classification"]["heldRawBoxCorroboratesCache"],1)
        self.assertEqual(q["classification"]["minutesHeld"],1)
        self.assertEqual(q["classification"]["offDecisionsHeld"],2)
        self.assertEqual(q["classification"]["defDecisionsHeld"],3)
    def test_date_mismatch(self):
        self.official[("10","1:1")]=(self.day-1,1)
        a,q=self.run_case()
        self.assertEqual(q["classification"]["official_date_mismatch"],1)
        self.assertTrue(np.array_equal(a,self.decisions[1:]))
    def test_team_mismatch(self):
        self.official[("10","1:3")]=(self.day,1)
        a,q=self.run_case()
        self.assertEqual(q["classification"]["official_team_identity_mismatch"],1)
    def test_minutes_mismatch(self):
        self.official[("10","1:1")]=(self.day,2)
        a,q=self.run_case()
        self.assertEqual(q["classification"]["official_minutes_mismatch"],1)
        self.assertEqual(a.shape,(2,5))
    def test_exact_identity_retained(self):
        self.official[("10","1:1")]=(self.day,1)
        a,q=self.run_case()
        self.assertEqual(q["heldRows"],0)
        self.assertTrue(np.array_equal(a,self.decisions))
    def test_duplicate_player_game_rejected(self):
        self.rows.append(self.rows[0])
        with self.assertRaises(AssertionError):self.run_case()
    def test_numeric_reconstruction_must_match(self):
        self.decisions[0,4]=4
        with self.assertRaises(AssertionError):self.run_case()
    def test_missing_game_distinct(self):
        self.official.pop(("10","2:2"))
        _,q=self.run_case()
        self.assertEqual(q["classification"]["official_game_missing"],1)
    def test_nonpositive_minutes(self):
        self.official[("10","1:1")]=(self.day,0)
        _,q=self.run_case()
        self.assertEqual(q["classification"]["official_nonpositive_minutes"],1)
if __name__=="__main__":unittest.main()
