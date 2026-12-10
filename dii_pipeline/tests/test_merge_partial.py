import unittest
from merge_partial import decide,merge,COUNTS
from tempfile import TemporaryDirectory
from pathlib import Path
from scrape_d2 import write_csv
class TestPartial(unittest.TestCase):
    def setUp(self):
        self.p={k:'0' for k in COUNTS};self.p.update(team_id='1',name='Player One',gp='2',minutes='20',pts='2',fgm='1',fga='3')
    def test_keep_old_if_missing(self):
        self.assertEqual(decide([self.p],[]),'invalid_or_missing')
        self.assertEqual(decide([self.p],[{**self.p,'name':'Other Player'}]),'player_missing')
    def test_keep_old_if_regressing(self):
        self.assertEqual(decide([self.p],[{**self.p,'minutes':'19'}]),'count_regression')
    def test_persist_missing_team(self):
        with TemporaryDirectory() as d:
            p=Path(d);write_csv(p/'old.csv',[self.p]);write_csv(p/'new.csv',[{**self.p,'team_id':'2'}])
            result=merge([p/'old.csv',p/'new.csv'],p/'out')
            self.assertEqual({x['team_id'] for x in result},{'1','2'})
    def test_accept_growth(self):
        self.assertEqual(decide([self.p],[{**self.p,'gp':'3','minutes':'30'}]),'accepted')
if __name__=='__main__':unittest.main()
