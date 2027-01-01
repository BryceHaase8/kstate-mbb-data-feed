import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from partial_lineups import anchored_segments,candidate,compare,hide_batch,truth
from test_phase1 import event,box
def shots(clock,players,team="1"):
    return [event(clock,"Jump Shot","A misses jumper",team=team,a=str(p)) for p in players]
class PartialLineups(unittest.TestCase):
    def test_dual_support(self):
        es=shots("18:00",range(1,6))+shots("3:00",range(1,6))
        self.assertEqual(anchored_segments(es,box(),"1"),[(0,1200,frozenset(map(str,range(1,6))),"dual")])
    def test_union_only(self):
        es=shots("18:00",[1,2])+shots("3:00",[3,4])
        self.assertEqual(anchored_segments(es,box(),"1")[0][3],"union")
    def test_unobserved_sub_can_invalidate(self):
        b=box();b["11"]=dict(b["1"],started=False)
        es=shots("18:00",range(1,6))+[event("10:00","Substitution","A subbing out",a="1"),event("10:00","Substitution","B subbing in",a="11")]
        es+=shots("3:00",[2,3,4,5])
        es+=shots("18:00",range(6,11),"2")+shots("3:00",range(6,11),"2")
        ref=truth(es,b);hidden=hide_batch(es,b);self.assertIsNotNone(hidden)
        rows=candidate(hidden,b);r=compare(rows,ref)
        self.assertGreater(r["all_incorrect_seconds"],0)
    def test_unknown_sub_splits(self):
        es=shots("18:00",range(1,6))+[event("10:00","Substitution","X subbing in",a="99")]+shots("3:00",[2,3])
        rr=anchored_segments(es,box(),"1")
        self.assertTrue(all(r<=600 or l>=600 for l,r,_,_ in rr))
    def test_no_period_inheritance(self):
        es=shots("18:00",range(1,6))+[dict(e,period_number="2") for e in shots("18:00",[1,2])]
        self.assertTrue(all(r<=1200 for l,r,_,_ in anchored_segments(es,box(),"1")))
    def test_conflicting_actor_excluded(self):
        b=box();b["11"]=dict(b["1"],started=False)
        es=shots("18:00",range(1,6))+shots("3:00",[11])
        self.assertEqual(anchored_segments(es,b,"1"),[])
    def test_reference_preserves_source_order_at_halftime(self):
        b=box();b["11"]=dict(b["1"],started=False)
        es=[dict(event("20:00","Substitution","A subbing out",a="1"),period_number="2"),
            dict(event("20:00","Substitution","B subbing in",a="11"),period_number="2"),
            event("0:00","Substitution","B subbing out",a="11"),
            event("0:00","Substitution","A subbing in",a="1")]
        r=truth(es,b)
        self.assertEqual(sum(u-l for l,u,_,_ in r),2400)
        self.assertTrue(all("1" in ss[0] and "11" not in ss[0] for _,_,ss,_ in r))
    def test_reference_rejects_invalid_substitution(self):
        with self.assertRaisesRegex(ValueError,"reference_substitution"):
            truth([event("15:00","Substitution","A subbing in",a="1")],box())
    def test_compare_overlap(self):
        a=frozenset("12345");b=frozenset("67890");c=frozenset("12346")
        ref=[(0,10,(a,b),"truth"),(10,20,(c,b),"truth")]
        r=compare([(5,15,(a,b),"dual")],ref)
        self.assertEqual((r["all_seconds"],r["all_incorrect_seconds"],r["dual_incorrect_seconds"]),(10,5,5))
if __name__=="__main__":unittest.main()
