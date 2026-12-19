from unittest import TestCase
from unittest.mock import patch
from nil_holdout import Path,verified

class Window(TestCase):
    def setUp(self):
        self.cover=dict(season=2027,latestScannedDate='2026-12-25',checkedAt='2026-12-25T16:00:00Z',
                        status='COMPLETE',publishedTotalGames=1,verifiedCompletedGames=1,
                        completedByDate={'2026-12-23':{'g':[50,70]}})
        self.rows=[[2027,'g','2026-12-23','a','b','home',70,50]]
    def load(self,path):
        if path.name=='coverage.json':return self.cover
        if path.name=='manifest.json':return dict(season=2027,gamesVerified=1)
        i=int(path.stem[-3:])
        return dict(season=2027,shard=i,players={'128':self.rows} if not i else {})
    def verify(self):
        with patch('nil_holdout.load',self.load):
            verified(Path('.'),'2026-12-19','2026-12-24')
    def test_idle_final_day(self):
        self.verify()
    def test_early_scan(self):
        self.cover['latestScannedDate']='2026-12-24'
        with self.assertRaises(SystemExit):self.verify()
    def test_missing(self):
        self.rows.clear()
        with self.assertRaisesRegex(ValueError,'boxes'):self.verify()
    def test_duplicate(self):
        self.rows*=2
        with self.assertRaisesRegex(ValueError,'Duplicate'):self.verify()
    def test_score(self):
        self.rows[0][6]=71
        with self.assertRaisesRegex(ValueError,'boxes'):self.verify()
