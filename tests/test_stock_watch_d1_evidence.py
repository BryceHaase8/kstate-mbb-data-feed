#!/usr/bin/env python3
"""The NIL scorer may not treat non-D-I games as D-I market evidence."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts/nil_model'))
from d1_box_evidence import aggregate,norm


class D1EvidenceTests(unittest.TestCase):
 def setUp(self):
  self.season={'season':2027,'gp':2,'gs':2,'minutes':60,'pts':20,'reb':10,'ast':4,'stl':2,
               'blk':0,'tov':3,'pf':1,'fgm':8,'fga':16,'three_pm':2,'three_pa':5,
               'ftm':2,'fta':3,'oreb':3,'dreb':7}
  self.rows=[
   [2027,'401','2026-11-01','D-I School','D-I Opponent','home',80,70,1,30,16,6,3,1,0,1,0,7,11,2,4,0,1,1,5],
   [2027,'402','2026-11-03','D-I School','Non-DI College','home',80,70,1,30,4,4,1,1,0,2,1,1,5,0,1,2,2,2,2]]
 def test_complete_box_excludes_only_non_di(self):
  row,qa=aggregate(self.season,self.rows,{'d i opponent'})
  self.assertEqual(qa['d1Games'],1)
  self.assertEqual(qa['nonD1Games'],1)
  self.assertEqual(row['pts'],16)
  self.assertEqual(row['minutes'],30)
  self.assertEqual(row['gp'],1)
  self.assertEqual(row['ppg'],16)
  self.assertEqual(row['three_pa'],4)
  self.assertAlmostEqual(row['three_pt_pct'],.5)
  self.assertAlmostEqual(row['ts_pct'],16/(2*(11+.44)))
 def test_do_not_accept_incomplete_or_silent_mismatch(self):
  self.assertEqual(aggregate(self.season,self.rows[:1],{'d i opponent'})[0],None)
  broken=[list(z) for z in self.rows]
  broken[0][10]=20
  row,why=aggregate(self.season,broken,{'d i opponent'})
  self.assertIsNone(row)
  self.assertIn('pts',why)
 def test_zero_di_games_do_not_fabricate_player_prices(self):
  row,reason=aggregate(self.season,self.rows,{'some other school'})
  self.assertIsNone(row)
  self.assertEqual(reason,'no_di_games')
 def test_normalization_is_not_fuzzy(self):
  self.assertEqual(norm("Saint Mary's Gaels"),'saint mary s gaels')
  self.assertNotEqual(norm('Rhodes Lynx'),norm('Rhodes College of Basketball'))


if __name__=='__main__':
 unittest.main()
