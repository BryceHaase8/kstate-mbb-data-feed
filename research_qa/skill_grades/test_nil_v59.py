from unittest import TestCase
from nil_v59 import pd,update

class TestCarry(TestCase):
    def row(self,ids,value,active=True,source='v4'):
        return pd.DataFrame([dict(played=frozenset(ids),market=value,stock=55000,
                                  source=source,active=active)],index=['id1'])

    def test_uncapped_and_repeat(self):
        s,_=update(self.row([1],50000),{})
        s,a=update(self.row([1,2],2100000),s)
        self.assertEqual(a.delta.iloc[0],2050000)
        s,a=update(self.row([1,2],90000),s)
        self.assertEqual(a.value.iloc[0],2100000)
        s,a=update(self.row([1,2,3],90000),s)
        self.assertEqual(a.delta.iloc[0],-2010000)

    def test_missing_and_correction(self):
        s,_=update(self.row([1,2],160000),{})
        s,_=update(self.row([],0).iloc[:0],s)
        for ids in ([1],[1,2]):
            s,a=update(self.row(ids,220000),s)
            self.assertEqual(a.value.iloc[0],160000)

    def test_overrides(self):
        for active,source in [(False,'school'),(True,'protected')]:
            s,_=update(self.row([1],160000),{})
            s,a=update(self.row([1,2],220000,active,source),s)
            self.assertEqual(a.value.iloc[0],55000)
