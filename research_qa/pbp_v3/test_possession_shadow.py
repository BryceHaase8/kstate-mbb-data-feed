import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import numpy as np
from possession_shadow import augment,guard_minutes
class PossessionShadow(unittest.TestCase):
    def setUp(self):
        self.keys=["1:1","2:2"]
        self.games=[(20261229,"100")]
        self.decisions=np.array([[20261229,0,10,8,7]],float)
        self.records=[["101",20261230,"1:1",12,9,10],["101",20261230,"2:2",15,11,12]]
        self.official={("101","1:1"):(20261230,12),("101","2:2"):(20261230,15)}
    def run_case(self):
        return augment(self.keys,self.games,self.decisions,self.records,self.official,20261230)
    def test_exact_append(self):
        a=self.run_case()
        self.assertTrue(np.array_equal(a[:1],self.decisions))
        self.assertEqual(a[1:,2:].sum(0).tolist(),[27,20,22])
    def test_existing_overage_never_increased(self):
        expanded=self.run_case()
        a,q=guard_minutes(self.keys,self.decisions,expanded,np.array([9.,20.]),20261230)
        self.assertEqual(q["baselineOverCapPlayers"],1)
        self.assertEqual(q["heldDecisionPlayerGames"],1)
        self.assertEqual(q["heldMinutes"],12)
        self.assertEqual(q["acceptedMinutes"],15)
        self.assertTrue(np.array_equal(a[:1],self.decisions))
        self.assertEqual(a[1,1],1)
    def test_candidate_overage_held(self):
        expanded=self.run_case()
        a,q=guard_minutes(self.keys,self.decisions,expanded,np.array([21.,20.]),20261230)
        self.assertEqual(q["baselineOverCapPlayers"],0)
        self.assertEqual(q["proposedOverCapPlayers"],1)
        self.assertEqual(q["acceptedDecisionPlayerGames"],1)
        self.assertTrue(q["legacyOveragesNotIncreased"])
    def test_complete_safe_addition(self):
        expanded=self.run_case()
        a,q=guard_minutes(self.keys,self.decisions,expanded,np.array([22.,15.]),20261230)
        self.assertTrue(np.array_equal(a,expanded))
        self.assertEqual(q["heldDecisionPlayerGames"],0)
    def test_duplicate(self):
        self.records.append(self.records[0])
        with self.assertRaises(AssertionError):self.run_case()
    def test_existing_game(self):
        self.games.append((20261230,"101"))
        with self.assertRaises(AssertionError):self.run_case()
    def test_official_minutes(self):
        self.records[0][3]=13
        with self.assertRaises(AssertionError):self.run_case()
    def test_future_date(self):
        self.records[0][1]=20261231
        with self.assertRaises(AssertionError):self.run_case()
if __name__=="__main__":unittest.main()
