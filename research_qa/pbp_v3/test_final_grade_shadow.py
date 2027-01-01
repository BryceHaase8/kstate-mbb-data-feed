import sys,unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import numpy as np
import final_grade_shadow as shadow
from final_grade_shadow import event_counts,partial_counts,verify_changes,model_directory
class FinalGradeShadow(unittest.TestCase):
    def test_existing_recovery_loader_not_reinstalled(self):
        # Provide a cached module rather than mocking global importlib;
        # unittest.mock itself relies on importlib to resolve patch targets.
        cached=SimpleNamespace(__file__="/scratch/models/daily_defense.py")
        with patch.dict(sys.modules,{"daily_defense":cached}), patch.object(shadow.hooks,"defense_hook",side_effect=AssertionError("Duplicate loader installation")) as hook:
            self.assertEqual(model_directory(),Path("/scratch/models"))
            self.assertIs(sys.modules["daily_defense"],cached)
            hook.assert_not_called()
    def test_disruption_counts(self):
        rows=np.array([[20261230,1,*range(10),1,0],[20261230,1,*range(10),0,0]])
        a=event_counts(rows,10,"disruption")
        self.assertTrue(np.array_equal(a[:5],np.tile([1,2],(5,1))))
        self.assertEqual(a[5:].sum(),0)
    def test_board_winners(self):
        rows=np.array([[20261230,1,*range(10),1,1],[20261230,1,*range(10),0,7]])
        a=event_counts(rows,10,"oreb")
        self.assertEqual(a[:,0].tolist(),[0,1,0,0,0,0,0,0,0,0])
        self.assertEqual(a[:,1].sum(),10)
    def test_only_exact_counts(self):
        a=np.zeros((2,2),int)
        rec={(1,0):(20261230,15,2,8,8),(1,1):(20261230,14,1,6,7),(2,1):(20261231,12,1,5,5)}
        self.assertEqual(partial_counts(a,rec,20261230).tolist(),[[2,8],[0,0]])
        self.assertEqual(a.sum(),0)
    def test_unrelated_skill_protected(self):
        a={"through":"2026-12-30","grades":{"1:2":{"rim":50,"shooting":60}}}
        b={"through":"2026-12-30","grades":{"1:2":{"rim":51,"shooting":60}}}
        verify_changes(a,b,{"rim"})
        b["grades"]["1:2"]["shooting"]=61
        with self.assertRaises(AssertionError):verify_changes(a,b,{"rim"})
if __name__=="__main__":unittest.main()
