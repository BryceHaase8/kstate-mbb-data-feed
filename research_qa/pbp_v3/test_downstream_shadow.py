import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from downstream_shadow import profile_compare,fit_compare,value_compare
class DownstreamShadow(unittest.TestCase):
    def test_profile_identity_and_losses(self):
        base=dict(version=4,season=2027,through="2026-12-30",count=1,players={"1:2306":dict(position="Guard",archetype="Lead Guard",traits=["Shooter"])})
        new=dict(base,players={"1:2306":dict(position="Guard",archetype="Lead Guard",traits=[])})
        self.assertEqual(profile_compare(base,new)["traitsLost"],1)
        self.assertEqual(profile_compare(base,new)["kstateChanged"],1)
        with self.assertRaises(AssertionError):profile_compare(base,dict(new,players={"2:2306":new["players"]["1:2306"]}))
    def test_fit_change(self):
        a=dict(through="2026-12-30",players={"1:2306":[50,1]})
        b=dict(a,players={"1:2306":[56,1]})
        self.assertEqual(fit_compare(a,b)["atLeast5"],1)
    def test_price_inputs_protected(self):
        a=dict(schema=1,season=2028,through="2026-12-30",asOf="2026-12-31",profilesThrough="2026-12-30",fitThrough="2026-12-30",reserve=525000,target=1,levels={"base":{"cost":1}},players={"1:2306":{"prices":[1],"mpg":20,"impact":1,"slot":"Guard"}})
        b=dict(a,players={"1:2306":dict(a["players"]["1:2306"],prices=[2])})
        with self.assertRaises(AssertionError):value_compare(a,b)
if __name__=="__main__":unittest.main()
