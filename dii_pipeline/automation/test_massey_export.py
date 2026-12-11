import unittest
from dii_portal_refresh import parse_authorized_ratings
class RatingsContract(unittest.TestCase):
    cross=[{'massey_id':'101','team_id':'1','massey_name':'Alpha St'},{'massey_id':'102','team_id':'2','massey_name':'Beta'}]
    header='season,massey_id,massey_name,rank,massey_power,massey_sos,as_of\n'
    a='2026-27,101,Alpha St,2,14.2,8.3,2026-12-10\n'
    b='2026-27,102,Beta,1,16,10,2026-12-10\n'
    def parse(self,data):return parse_authorized_ratings(self.header+data,self.cross,'2026-12-07','2026-12-10')
    def test_valid(self):
        date,ratings=self.parse(self.a+self.b)
        self.assertEqual(date,'2026-12-10')
        self.assertEqual(ratings['2'],{'rank':1,'power':16.,'sos':10.})
    def test_reject_incomplete(self):
        with self.assertRaises(ValueError):self.parse(self.a)
    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):self.parse(self.a+self.a+self.b)
    def test_reject_wrong_season_name_and_duplicate_ranks(self):
        for b in (self.b.replace('2026-27','2025-26'),self.b.replace('Beta','Other'),self.b.replace('Beta,1','Beta,2')):
            with self.assertRaises(ValueError):self.parse(self.a+b)
    def test_reject_old_future_and_mixed(self):
        for date in ('2026-12-06','2026-12-11','2026-12-09'):
            with self.assertRaises(ValueError):self.parse(self.a+self.b.replace('2026-12-10',date))
    def test_reject_nonfinite(self):
        with self.assertRaises(ValueError):self.parse(self.a+self.b.replace(',16,',',nan,'))
if __name__=='__main__':unittest.main()
