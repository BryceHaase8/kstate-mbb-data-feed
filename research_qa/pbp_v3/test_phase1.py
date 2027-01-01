import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from pbp_v3_audit import db,final_ft,shot_diagnostic,prefix,deadball_counts
def event(t,kind,text,team="1",a="",b=""):
    return dict(period_number="1",clock_display_value=t,type_text=kind,text=text,team_id=team,athlete_id_1=a,athlete_id_2=b,coordinate_x="",coordinate_y="",score_value="")
def box():
    return {str(i):dict(team="1" if i<=5 else "2",started=True,minutes=20,fga=0,fgm=0,three_pa=0,three_pm=0) for i in range(1,11)}
class Audit(unittest.TestCase):
    def test_missing_miss(self):
        b=box();b["1"]["fga"]=2
        self.assertEqual(shot_diagnostic([event("15:00","Jump Shot","A misses jumper",a="1")],b),("missing_misses_only",1,0,1))
    def test_extra_attempt(self):
        self.assertEqual(shot_diagnostic([event("15:00","Jump Shot","A misses jumper",a="1")],box())[0],"extra_attempt")
    def test_missing_make(self):
        b=box();b["1"].update(fga=1,fgm=1)
        self.assertEqual(shot_diagnostic([],b)[0],"make_mismatch")
    def test_identity(self):
        self.assertEqual(shot_diagnostic([event("15:00","Jump Shot","A misses jumper",a="99")],box())[0],"unknown_identity")
    def test_deadball(self):
        es=[event("15:00","Free Throw","A misses free throw 2 of 2",a="1"),event("14:59","Defensive Rebound","Dead-ball team rebound",team="2"),event("14:45","Jump Shot","B misses jumper",team="2",a="6")]
        self.assertTrue(db(es[1]));self.assertTrue(final_ft(es[0]))
        c=deadball_counts(es);self.assertEqual(c["missed_final_ft_next_offense_support"],1)
        self.assertEqual(c["classified_live_rebound_by_portal"],1)
    def test_technical_not_final(self):
        self.assertFalse(final_ft(event("15:00","Free Throw","A misses technical free throw 1 of 1",a="1")))
    def test_prefix_stop(self):
        es=[event("15:00","Jump Shot","A misses jumper",a="1"),event("14:00","Substitution","Z subbing in",a="99"),event("12:00","Jump Shot","A misses jumper",a="1")]
        why,c,m=prefix(es,box());self.assertEqual((why,c["shot"],m),("substitution",1,5))
    def test_invalid_actor_stops(self):
        why,c,m=prefix([event("15:00","Jump Shot","A misses jumper",a="6")],box());self.assertEqual((why,c["shot"],m),("event_lineup",0,0))
    def test_no_restart(self):
        es=[event("15:00","Jump Shot","A misses jumper",a="1"),dict(event("15:00","Jump Shot","A misses jumper",a="1"),period_number="2")]
        self.assertEqual(prefix(es,box())[1]["shot"],1)
if __name__=="__main__":unittest.main()
