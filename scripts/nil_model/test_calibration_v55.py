"""Regression checks for the V5.5 publisher overlay. No secret or network required."""
import unittest
from copy import deepcopy
import pandas as pd
from calibration_v55 import BASE, RELEASE, overlay

class OverlayTests(unittest.TestCase):
    def setUp(self):
        self.x=pd.DataFrame(dict(
            stock=[100000]*5,active=[True]*4+[False],
            group=['jump','other','unranked','provisional','other'],
            select=[120000,110000,85000,160000,150000],team=['school']*5,
            events=[frozenset(['1','2'])]*5),index=list('12345'))
        self.base=dict(release=BASE,byESPNId={
            i:dict(value=100000,status='UPDATED' if r.active else 'HELD_LAST_VALID',
                   anchorType='SITE_UNMODELED_PROVISIONAL_50000' if i=='4' else 'V4_OR_ARCHIVED_ESPN')
            for i,r in self.x.iterrows()})

    def test_first_and_repeat(self):
        model=deepcopy(self.base)
        prices=overlay(self.x,model,self.base)
        self.assertEqual(prices.tolist(),[110000,105000,85000,100000,100000])
        self.assertEqual(model['release'],RELEASE)
        fresh=deepcopy(self.base)
        overlay(self.x.assign(select=[94000]*5),fresh,model)
        self.assertEqual(model,fresh)
        for i in '45':
            self.assertEqual(model['byESPNId'][i],self.base['byESPNId'][i])

    def test_quiet_day(self):
        model=deepcopy(self.base)
        overlay(self.x,model,self.base)
        self.x.at['3','events']=frozenset(['1','2','3'])
        self.x.at['3','select']=99000
        with self.assertRaisesRegex(ValueError,'insufficient'):
            overlay(self.x,deepcopy(self.base),model)

    def test_staff_override(self):
        self.base['byESPNId']['1']['anchorType']='INTERNATIONAL_PRO_PRESEASON_STAFF_REVIEWED'
        with self.assertRaisesRegex(ValueError,'Protected'):
            overlay(self.x,deepcopy(self.base),self.base)

if __name__=='__main__':unittest.main()
