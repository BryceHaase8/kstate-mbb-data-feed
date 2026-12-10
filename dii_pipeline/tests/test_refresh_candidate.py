import unittest
from refresh_candidate import check
from build_portal_preview import record,partial_rows
from scrape_d2 import STATS,ADD
from pathlib import Path
import tempfile,csv
class RefreshTest(unittest.TestCase):
    def setUp(self):
        self.audit=dict(stats_status='validated',roster_status='parsed',stat_players='1')
        self.p=dict(player_key='1:a',stats_status='reported',height_in='76',position='G',**{k:'1' for k in STATS})
        self.t=[dict(side=s,**{k:'1' for k in ['gp']+ADD}) for s in ('team','opponents')]
    def decision(self,a=None,p=None,t=None):
        return check(self.audit,a or self.audit,[self.p],[p or self.p],self.t,t or self.t)
    def test_same_or_growing_counts(self):
        self.assertEqual(self.decision(),'accepted')
        self.assertEqual(self.decision(p={**self.p,'pts':'2'}),'accepted')
    def test_hold_on_source_failure(self):
        self.assertEqual(self.decision(a={**self.audit,'stats_status':'failed'}),'source_failed')
    def test_hold_on_shrinking_count(self):
        self.assertEqual(self.decision(p={**self.p,'pts':'0'}),'cumulative_player_count_regression:pts')
    def test_hold_on_missing_position(self):
        self.assertEqual(self.decision(p={**self.p,'position':''}),'demographic_regression:position')
    def test_hold_on_missing_player(self):
        self.assertEqual(self.decision(p={**self.p,'player_key':'1:b'}),'existing_player_missing')
    def test_team_totals_guard(self):
        self.assertEqual(self.decision(t=[{**self.t[0],'gp':'0'},self.t[1]]),'cumulative_team_count_regression:gp')
    def test_portal_mapping(self):
        r=record(dict(season='2026-27',name='Test Player',team_id='d2:1',team='Test',stats_status='reported',source_player_key='1:a',gp=2,fg2m=3,fg2a=6,fg3m=2,fg3a=4,fg3_pct=.5,pts_pg=7.0,fga=10,ast=3,tov=2),2027)
        self.assertEqual((r['teamId'],r['season'],r['three_pm'],r['three_pt_pct'],r['ppg'],r['ast_to'] ),('d2:1',2027,2,.5,7.0,1.5))
    def test_missing_data_preserved(self):
        r=record(dict(season='2026-27',name='Test Player',team_id='d2:1',team='Test',stats_status='not_reported',source_player_key='1:a'),2027)
        self.assertIsNone(r['ppg']);self.assertIsNone(r['ast_to'])
    def test_partial_not_promoted(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'partial.csv'
            row=dict(team_id='1',name='Test Player',source_url='https://example.org',**{k:1 for k in ['gp','minutes','pts','fgm','fga','fg3m','fg3a','ftm','fta','oreb','dreb','reb','ast','stl','blk']})
            with path.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=list(row));w.writeheader();w.writerow(row)
            team=dict(team_id='d2:1',name='Test',stats_status='failed')
            p=partial_rows([path],[team])[0]
            self.assertEqual(p['statsStatus'],'partial_unreconciled')
            self.assertIsNone(p['tov']);self.assertIsNone(p['gs'])
            self.assertEqual(partial_rows([path],[{**team,'stats_status':'validated'}]),[])
if __name__=='__main__':unittest.main()
