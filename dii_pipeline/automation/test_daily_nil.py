"""Private daily scoring regression checks, no network or Sheet writes."""
import copy,unittest
from pathlib import Path
from daily_nil import price,reconcile,good_stats
from score_sealed import open_seed

class DailyNIL(unittest.TestCase):
    def setUp(self):
        self.player=dict(id='dii:1:100',name='Player A',school='School A',fetchedAt='2026-12-09T12:00:00Z',status='reported',gp=5,gs=2,mpg=20,ppg=10,rpg=2,apg=2,twoPM=15,twoPA=30,threePM=5,threePA=10,ftm=5,fta=6,estimatedNil=25000,nilAsOf='2026-12-09T12:00:00Z')
        self.old=dict(season='2026-27',division='DII',sourceFetchedThrough='2026-12-09T12:00:00Z',masseyAsOf='2026-12-07',players=[self.player])
        self.new=copy.deepcopy(self.old)
        self.new['sourceFetchedThrough']='2026-12-10T12:00:00Z'
        self.new['players'][0]['fetchedAt']=self.new['sourceFetchedThrough']
    def test_exact_seed(self):
        m,a=open_seed(Path(__file__).parent/'model/sealed_seed.json.b64')
        self.assertEqual(len(a),3889)
        self.assertEqual(len(m['models']),3)
    def test_policy_bounds(self):
        self.assertEqual(price(0),10000)
        self.assertEqual(price(1500000),500000)
        self.assertEqual(price(20000000),500000)
        self.assertLess(price(300000),price(600000))
    def test_accept_current_line(self):
        self.assertTrue(good_stats(self.player))
        self.assertEqual(reconcile(self.new,self.old),(set(),0))
    def test_hold_conflicting_identity(self):
        self.new['players'][0]['name']='Other Player'
        self.assertEqual(reconcile(self.new,self.old),({'dii:1:100'},1))
        self.assertEqual(self.new['players'][0],self.player)
    def test_hold_regressed_line(self):
        self.new['players'][0].update(gp=4,ppg=12.5)
        self.assertEqual(reconcile(self.new,self.old),({'dii:1:100'},0))
        self.assertEqual(self.new['players'][0],self.player)
    def test_hold_missing_player(self):
        self.new['players']=[]
        self.assertEqual(reconcile(self.new,self.old),({'dii:1:100'},0))
    def test_reject_stale_snapshot(self):
        self.new['sourceFetchedThrough']='2026-12-08T12:00:00Z'
        with self.assertRaises(ValueError):reconcile(self.new,self.old)
    def test_reject_duplicate_identity(self):
        self.new['players'].append(copy.deepcopy(self.new['players'][0]))
        with self.assertRaises(ValueError):reconcile(self.new,self.old)

if __name__=='__main__':unittest.main()
