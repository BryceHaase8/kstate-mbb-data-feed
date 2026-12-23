import unittest,copy
from unittest.mock import patch
import stage_recovery as s

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.gid='401918995'
        self.shots={'123':[[self.gid,'1','2',2,1,0,5,None,'Rim']]}
        self.lineup={'123':{'boxMinutes':10}}
        self.events=[{}]*50
    def run_candidate(self,old,shots,lineup):
        with patch.object(s.p,'shot_game',return_value=(shots,None)),patch.object(s.p,'lineup_game',return_value=(lineup,None)):
            return s.candidate(self.gid,self.events,{}, {},old)
    def test_new_shots(self):
        r=self.run_candidate({},self.shots,None)
        self.assertEqual(r['shots'],self.shots)
        self.assertIsNone(r['lineup'])
    def test_existing_shots_preserved(self):
        r=self.run_candidate({'shots':self.shots},self.shots,self.lineup)
        self.assertEqual(r['shots'],self.shots)
        self.assertEqual(r['lineup'],self.lineup)
        self.assertIsNone(self.run_candidate({'shots':self.shots},{'123':[]},self.lineup))
        self.assertIsNone(self.run_candidate({'shots':self.shots},self.shots,None))
    def test_reject_bad_or_fully_verified(self):
        self.assertIsNone(self.run_candidate({},None,None))
        self.assertIsNone(self.run_candidate({'shots':self.shots,'lineup':self.lineup},self.shots,self.lineup))
        self.assertIsNone(s.candidate(self.gid,[],{}, {},{}))
    def test_append_only(self):
        before={k:({'gamesVerified':1},{}) for k in s.KINDS}
        after={k:({'gamesVerified':1},{}) for k in s.KINDS}
        after['shots']=({'gamesVerified':2},copy.deepcopy(self.shots))
        expected={self.gid:{'shots':self.shots,'lineup':None}}
        result=s.check_shards(before,after,expected,{self.gid:{}})
        self.assertEqual(result['shots'],1)
        after['shots'][1]['999']=[]
        with self.assertRaises(ValueError):s.check_shards(before,after,expected,{self.gid:{}})
if __name__=='__main__':unittest.main()
