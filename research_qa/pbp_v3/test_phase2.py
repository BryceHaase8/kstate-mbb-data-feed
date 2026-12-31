import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from phase2 import enumerate_events,event_rows,row_for,board_exact,possession_diagnostic
from test_phase1 import event,box
import pbp_recovery_core as core

def fixture():
    b=box();b["11"]=dict(b["1"],started=False)
    ids={p+":"+r["team"]:i for i,(p,r) in enumerate(b.items())}
    # Sub out 1, shot by 2, sub in 11. The shot can have either lineup.
    es=[event("15:00","Substitution","A subbing out",a="1"),
        dict(event("15:00","Jump Shot","B misses jumper",a="2"),coordinate_x="25",coordinate_y="10"),
        event("15:00","Substitution","C subbing in",a="11"),
        dict(event("14:00","Jump Shot","B misses jumper",a="2"),coordinate_x="25",coordinate_y="10")]
    return b,ids,es
class Phase2(unittest.TestCase):
    def test_exact_representative(self):
        b,ids,es=fixture();t,e,a,m=enumerate_events(es,b)
        old,amb,moved,why=core.reconcile(es,b)
        self.assertEqual(([x for x,_ in e],a,m),(old,amb,moved))
        self.assertEqual(a,{"shot":1})
    def test_ambiguous_shot(self):
        b,ids,es=fixture();t,e,a,m=enumerate_events(es,b)
        allr,keep,drop=event_rows(e,t,b,ids,"halfcourt","rim")
        self.assertEqual((len(allr),len(keep),len(drop)),(2,1,1))
    def test_disruption_same_denominator(self):
        b,ids,es=fixture();t,e,a,m=enumerate_events(es,b)
        self.assertEqual(tuple(map(len,event_rows(e,t,b,ids,"halfcourt","disruption"))),(2,1,1))
    def test_actor_forces_lineup(self):
        b,ids,es=fixture();es[1]["athlete_id_1"]="1"
        t,e,a,m=enumerate_events(es,b)
        self.assertEqual(a,{})
        self.assertEqual(tuple(map(len,event_rows(e,t,b,ids,"halfcourt","rim"))),(2,2,0))
    def test_board_does_not_use_shot_rows(self):
        b,ids,es=fixture();es.append(event("13:00","Defensive Rebound","D defensive rebound",team="2",a="6"))
        t,e,a,m=enumerate_events(es,b)
        self.assertEqual(tuple(map(len,event_rows(e,t,b,ids,"halfcourt","dreb"))),(1,1,0))
    def test_ambiguous_board(self):
        b,ids,es=fixture();es[1]=event("15:00","Defensive Rebound","D defensive rebound",team="2",a="6")
        t,e,a,m=enumerate_events(es,b)
        self.assertEqual(tuple(map(len,event_rows(e,t,b,ids,"halfcourt","dreb"))),(1,0,1))
    def test_team_board_not_individual(self):
        b,ids,es=fixture();es[1]=event("15:00","Defensive Rebound","Team defensive rebound",team="2")
        t,e,a,m=enumerate_events(es,b)
        self.assertEqual(tuple(map(len,event_rows(e,t,b,ids,"halfcourt","dreb"))),(0,0,0))
    def test_invalid_actor_not_used(self):
        b,ids,es=fixture();es[-1]["athlete_id_1"]="1"
        t,e,a,m=enumerate_events(es,b)
        with self.assertRaises(AssertionError):event_rows(e,t,b,ids,"halfcourt","rim")
    def test_no_missing_rebound_win(self):
        row=[0]*10+[1,3];g=[0]*25;g[9]=10;g[24]=1
        self.assertTrue(board_exact([row],{("a","1"):g},{"a:1":3},"dreb"))
        self.assertFalse(board_exact([],{("a","1"):g},{"a:1":3},"dreb"))
    def test_possession_needs_full_scoring(self):
        b,ids,es=fixture();t,e,a,m=enumerate_events(es,b)
        g=[0]*25;g[18]=2
        self.assertEqual(possession_diagnostic(e,t,b,{("2","1"):g})["ambiguous_fga"],1)
        g[18]=3
        with self.assertRaises(ValueError):possession_diagnostic(e,t,b,{("2","1"):g})
if __name__=="__main__":unittest.main()
