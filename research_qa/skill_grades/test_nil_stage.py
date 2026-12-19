from unittest import TestCase
from nil_stage import adjust,pd

def sample():
    return pd.DataFrame(dict(stock=[10000]*5,active=[True]*4+[False],
        group=['jump','other','other','provisional','other'],
        select=[11000,10999,9200,30000,12000],team=['a']*5,events=[{1}]*5))

class Calibration(TestCase):
    def test_repeat(self):
        x=sample()
        x['candidate']=adjust(x,None)
        self.assertEqual(x.candidate.sum(),50000)
        self.assertEqual(x.candidate.tolist(),[10400,10400,9200,10000,10000])
        self.assertTrue(adjust(x,x).equals(x.candidate))
        self.assertTrue(adjust(x.iloc[::-1],None).sort_index().equals(x.candidate))

    def test_quiet(self):
        x=sample()
        x['candidate']=adjust(x,None)
        y=x.copy()
        y.at[2,'events']={1,2}
        y.at[2,'select']=9900
        with self.assertRaisesRegex(ValueError,'insufficient'):
            adjust(y,x)

    def test_one_direction(self):
        x=sample()
        x['select']=7000
        self.assertTrue(adjust(x,None).equals(x.stock))
        x['active']=False
        self.assertTrue(adjust(x,None).equals(x.stock))

    def test_bad_floor(self):
        x=sample()
        x['stock']=4000
        with self.assertRaises(ValueError):adjust(x,None)
