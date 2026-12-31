import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import numpy as np
from score_shadow import append_rows,summary,kstate_team
class Shadow(unittest.TestCase):
    def test_append(self):
        keys=[str(i)+":1" for i in range(10)]
        a=np.asarray([[20261229,100,*range(10),1,0]])
        data=(keys,[],np.zeros((0,5)),a,{})
        b=append_rows(data,[[20261230,101,*range(10),0,0]])
        self.assertTrue(np.array_equal(b[3][:1],a))
        self.assertEqual(len(b[3]),2)
        with self.assertRaises(ValueError):append_rows(data,[[20261230,100,*range(10),0,0]])
    def test_bad_identity(self):
        a=np.asarray([[20261229,100,*range(10),1,0]])
        with self.assertRaises(ValueError):append_rows((["1:1"],[],[],a,{}),[[20261230,101,*range(10),0,0]])
    def test_team_identity(self):
        self.assertEqual(kstate_team({"teams":{"2306":"Kansas State Wildcats","2305":"Kansas Jayhawks"}}),"2306")
        with self.assertRaises(ValueError):kstate_team({"teams":{"2306":"Kansas Jayhawks"}})
    def test_summary(self):
        r=summary({"1:1":50,"2:2":75},{"1:1":55,"2:2":74},["1:1","2:2"],"1")
        self.assertEqual((r["changed"],r["atLeast5"],r["kstateMaxAbs"]),(2,1,5))
if __name__=="__main__":unittest.main()
