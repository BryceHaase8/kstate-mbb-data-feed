import datetime, unittest
from unittest.mock import patch
import morning_report as m

class TestMorningReport(unittest.TestCase):
    def test_selection(self):
        day=datetime.date(2026,12,23)
        rows=[dict(id=str(i),date='2026-12-01',group='lineup_rejected') for i in range(1000)]
        rows += [dict(id='recent',date='2026-12-22',group='missing')]
        rows += [dict(id='c'+str(i),date='2026-12-01',group='verified_control') for i in range(12)]
        a=m.select(rows,day);b=m.select(rows,day+datetime.timedelta(days=1))
        self.assertEqual(len(a),608)
        self.assertEqual(len({r['id'] for r in a}),608)
        self.assertEqual(a[0]['id'],'recent')
        self.assertEqual(sum(r['group']=='verified_control' for r in a),8)
        self.assertNotEqual({r['id'] for r in a},{r['id'] for r in b})
        self.assertEqual(a,m.select(rows,day))
        self.assertEqual(len(m.select(rows[:20]+rows[-12:],day)),28)

    def test_recovery_uses_published_baseline_not_old_replay(self):
        r=dict(id='1',group='lineup_rejected',verified_shots='True',verified_lineup='False')
        with patch.object(m,'validate',side_effect=[(False,False,'bad','bad'),(True,True,None,None)]):
            x=m.compare(r,[],[],{}, {})
        self.assertFalse(x['recover_shots'])
        self.assertTrue(x['recover_lineup'])
        r.update(verified_shots='False',group='shots_rejected')
        with patch.object(m,'validate',side_effect=[(False,False,'bad','bad'),(True,False,None,'bad')]):
            x=m.compare(r,[],[],{}, {})
        self.assertTrue(x['recover_shots'])
        self.assertFalse(x['recover_lineup'])

    def test_normalization(self):
        self.assertEqual(m.sig({'team_id':'123.0','coordinate_x':'0.00'}),m.sig({'team_id':'123','coordinate_x':'0'}))
        self.assertNotEqual(m.sig({'coordinate_x':'0'}),m.sig({'coordinate_x':'1'}))

if __name__=='__main__':unittest.main()
