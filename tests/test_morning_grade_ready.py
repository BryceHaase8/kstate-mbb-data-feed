import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from morning_grade_ready import decision

class Ready(unittest.TestCase):
    def setUp(self):
        self.stamp="2026-12-30T14:07:00+00:00"
        self.subject="Refresh Synergy pregame exports"
        self.m=dict(season=2027,latestGameDate="2026-12-29",gamesVerified=2873)
        self.c=dict(status="COMPLETE",verifiedCompletedGames=2873)
        self.r=dict(policy="pbp-recovery-v2.0",through="2026-12-29",strictCachesPreserved=True)
        self.g=dict(season=2027,through="2026-12-28")
    def check(self):return decision(self.stamp,self.subject,self.m,self.c,self.r,self.g)
    def test_ready(self):self.assertEqual(self.check(),"dispatch:2026-12-29")
    def test_existing(self):
        self.g["through"]="2026-12-29";self.assertEqual(self.check(),"hold:grades_current")
    def test_old_export(self):
        self.stamp="2026-12-29T14:07:00+00:00";self.assertEqual(self.check(),"hold:grades_current")
    def test_cutoff(self):
        self.m["latestGameDate"]="2026-12-28";self.assertEqual(self.check(),"hold:cutoff_mismatch")
    def test_recovery(self):
        self.r["through"]="2026-12-28";self.assertEqual(self.check(),"hold:recovery_pending")
    def test_coverage(self):
        self.c["missingGameIds"]=["1"];self.assertEqual(self.check(),"hold:factual_coverage")
    def test_bad_export(self):
        self.subject="Edit README";self.assertEqual(self.check(),"hold:unrecognized_export")
    def test_dst(self):
        self.stamp="2027-03-14T12:05:00+00:00";self.m["latestGameDate"]=self.r["through"]="2027-03-13";self.g["through"]="2027-03-12";self.assertEqual(self.check(),"dispatch:2027-03-13")
if __name__=="__main__":unittest.main()
