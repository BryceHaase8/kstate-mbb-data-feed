import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from lineup_robustness import completion,confirmed_segments,refined,challenges,error_mechanism
from test_phase1 import event,box
from test_partial_lineups import shots
from partial_lineups import candidate
class LineupRobustness(unittest.TestCase):
    def test_confirmation_edges(self):
        p=frozenset("12345")
        self.assertEqual(completion(0,{"1"},[(20,{"2","3"}),(40,{"4","5"})],p),40)
        self.assertEqual(completion(100,{"1"},[(60,{"4","5"}),(80,{"2","3"})],p,True),60)
    def test_trimmed_interval(self):
        es=shots("18:00",range(1,6))+shots("3:00",range(1,6))
        self.assertEqual(confirmed_segments(es,box(),"1"),[(0,1020,frozenset(map(str,range(1,6))),"dual")])
    def test_both_teams_subset(self):
        es=shots("18:00",range(1,6))+shots("3:00",range(1,6))
        es+=shots("18:00",range(6,11),"2")+shots("2:00",range(6,11),"2")
        old=candidate(es,box());new=refined(es,box(),old)
        self.assertEqual(sum(r-l for l,r,_,_ in old),1200)
        self.assertEqual(sum(r-l for l,r,_,_ in new),1020)
    def test_incomplete_boundary(self):
        es=shots("18:00",range(1,6))+[event("10:00","Substitution","A subbing out",a="1")]
        es+=shots("3:00",[2,3,4,5])
        self.assertEqual(confirmed_segments(es,box(),"1"),[])
    def test_mask_patterns(self):
        b=box();b["11"]=dict(b["1"],started=False);b["12"]=dict(b["6"],started=False)
        es=[event("10:00","Substitution","A subbing out",a="1"),event("10:00","Substitution","B subbing in",a="11")]
        es+=[dict(event("10:00","Substitution","C subbing out",team="2",a="6"),period_number="2"),dict(event("10:00","Substitution","D subbing in",team="2",a="12"),period_number="2")]
        d=dict(challenges(es,b))
        self.assertEqual({k:len(v) for k,v in d.items()},{"single_direction":3,"one_batch":2,"opposing_batches":0})
    def test_error_mechanism(self):
        a=frozenset("12345");b=frozenset("67890");c=frozenset("12346")
        rows=[(0,20,(a,b),"dual")]
        ref=[(0,10,(a,b),"truth"),(10,20,(c,b),"truth")]
        r=error_mechanism(rows,ref,[event("19:50","Substitution","A subbing out",a="1")],[])
        self.assertEqual((r["incorrectSeconds"],r["hiddenTransitionInsideIntervalSeconds"],r["wrongAtIntervalEdgeSeconds"]),(10,10,10))
if __name__=="__main__":unittest.main()
