import sys,unittest,tempfile,gzip,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from pbp_recovery_reader import metric_input,read_game
from pbp_recovery_core import dedup,remove_zero_stint
class RecoveryTests(unittest.TestCase):
    def sample(self,amb):
        return dict(schemaVersion=2,season=2027,gameId="1",policy="pbp-recovery-v2.0",ambiguity=amb,positions=True,fullLineup=None,replay=dict(events=[{}],box={"1":{}},provisionalLineup={"1":{}}))
    def test_ft_ambiguity(self):
        r=self.sample({"ft":1})
        self.assertIsNotNone(metric_input(r,"rim"))
        self.assertIsNone(metric_input(r,"possession"))
    def test_shot_ambiguity(self):
        r=self.sample({"shot":1})
        for k in ("rim","disruption","oreb","dreb","possession"):self.assertIsNone(metric_input(r,k))
    def test_rebound_prior_gate(self):
        r=self.sample({"oreb":1})
        self.assertIsNone(metric_input(r,"possession"));self.assertIsNone(metric_input(r,"oreb"));self.assertIsNotNone(metric_input(r,"rim"))
    def test_lineup_leak(self):
        r=self.sample({"ft":1});r["fullLineup"]={"1":{}}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"1.json.gz";p.write_bytes(gzip.compress(json.dumps(r).encode()))
            with self.assertRaises(ValueError):read_game(p)
    def test_no_unverified_replay(self):
        r=self.sample({});r["positions"]=False;r["replay"]=None
        self.assertIsNone(metric_input(r,"rim"))
    def test_exact_duplicate_not_inverse(self):
        def ev(text):return dict(period_number="1",clock_display_value="3:20",type_text="Substitution",text=text,team_id="1",athlete_id_1="10",athlete_id_2="")
        x=ev("A subbing in");y=ev("A subbing out")
        self.assertEqual(dedup([x,x,y,x]),([x,y,x],1))
    def test_zero_stint_requires_roster_match(self):
        x=dict(period_number="1",clock_display_value="3:20",type_text="Substitution",text="A subbing in",team_id="1",athlete_id_1="10",athlete_id_2="")
        y=dict(x,text="A subbing out")
        self.assertEqual(remove_zero_stint([x,y],{},{"10":["10","A","1"]}),([],1))
        self.assertEqual(remove_zero_stint([x,y],{},{"10":["10","A","2"]}),([x,y],0))
if __name__=="__main__":unittest.main()
