#!/usr/bin/env python3
"""Offline policy/identity QA; does not invoke the private NIL model."""
import ast
import json
import math
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ANCHOR=ROOT/'public/stock_watch/preseason_2027_original_6010_2026_10_27.json'
PUBLISHED=ROOT/'public/stock_watch/preseason_2027_pre_international_20261027.json'
CALIBRATED=ROOT/'public/stock_watch/preseason_2027_before_top100_20261027.json'
FINAL=ROOT/'public/stock_watch/preseason_2027.json'
TOP22=ROOT/'public/stock_watch/international_top100_noncollege_2027_priors.json'
PRO=ROOT/'public/stock_watch/international_pro_2027_market_priors.json'
ADDENDUM=ROOT/'public/stock_watch/roster_2027_new_id_v4_proxy_addendum.json'
STAGED=ROOT/'public/stock_watch/v4_preseason_2027_candidate.json'
ARCHIVE=ROOT/'public/stock_watch/preseason_2027_legacy_2026_10_24.json'
ROOKIES=ROOT/'public/stock_watch/freshman_preseason_2027_candidate.json'
OTHERS=ROOT/'public/stock_watch/roster_other_preseason_2027_candidate.json'
ENGINE=ROOT/'scripts/nil_model/nil_season_engine.py'
COMPOSE=ROOT/'scripts/nil_model/compose_v4_2027_candidate.py'
FALLBACKS=("4848644","4895795","5081348","5101798","5164560","5174319",
"5175797","5175921","5176224","5183293","5193438","5221332","5238203",
"5240527","5241773","5243336","5243379","5252606","5311610","5311767",
"5311888","5311913","5311932","5312047","5312051","5312312","5312320",
"5312654","5312920","5312922","5313054","5313072","5313078","5313127",
"5313383","5313575","5313660","5313700","5313756","5313860","5314359",
"5314478","5314625","5314648","5314703","5314757","5314796","5314857",
"5315593","5315594","5317337","5325995")

def isolated_function(path,name,context):
    module=ast.parse(path.read_text())
    candidate=[x for x in module.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name==name]
    if len(candidate)!=1:raise ValueError("Function missing or duplicated: "+name)
    exec(compile(ast.Module(body=candidate,type_ignores=[]),str(path),"exec"),context)
    return context[name]

class PreseasonIntegrationQA(unittest.TestCase):
    def test_source_is_valid_python(self):
        for source in (ENGINE,COMPOSE):
            ast.parse(source.read_text())
    def test_full_ESPN_id_set_preserved(self):
        previous=json.loads(ANCHOR.read_text())
        backup=json.loads(ARCHIVE.read_text())
        staged=json.loads(STAGED.read_text())
        rookies=json.loads(ROOKIES.read_text())
        others=json.loads(OTHERS.read_text())
        self.assertEqual(len(staged['byESPNId']),3052)
        self.assertEqual(len(rookies['byESPNId']),1420)
        self.assertEqual(len(previous['byESPNId']),6010)
        self.assertEqual(len(others['byESPNId']),1538)
        self.assertFalse(set(staged['byESPNId']) & set(rookies['byESPNId']))
        self.assertEqual(set(previous['byESPNId']),set(staged['byESPNId']) | set(rookies['byESPNId']) | set(others['byESPNId']))
        self.assertEqual(set(backup['byESPNId']),set(staged['byESPNId'])-{'5281366'})
        for id,price in {**staged['byESPNId'],**rookies['byESPNId'],**others['byESPNId']}.items():
            self.assertEqual(previous['byESPNId'][id],price,id)
        self.assertEqual(previous['baselineVersion'],'V4_3052_HS_1420_ROSTER_EXISTING_1538_2026_10_27')
        supplement=json.loads(ADDENDUM.read_text())
        published=json.loads(PUBLISHED.read_text())
        self.assertEqual(len(supplement['byESPNId']),47)
        self.assertEqual(published['playerCount'],6057)
        calibrated=json.loads(CALIBRATED.read_text())
        pro=json.loads(PRO.read_text())
        self.assertEqual(len(pro['byESPNId']),12)
        self.assertEqual(calibrated['byESPNId'],{**published['byESPNId'],**pro['byESPNId']})
        final=json.loads(FINAL.read_text())
        top22=json.loads(TOP22.read_text())
        self.assertEqual(final['byESPNId'],{**calibrated['byESPNId'],**top22['byESPNId'],**json.loads((ROOT/'public/stock_watch/international_top100_staff_review_20271027.json').read_text())['byESPNId']})
        self.assertEqual(published['byESPNId'],{**previous['byESPNId'],**supplement['byESPNId']})
        self.assertEqual(supplement['methodByESPNId']['5281137'],'V4_TEAM_COHORT_PROXY_NO_STATS')
        self.assertEqual(sum(staged['byESPNId'][k]!=v for k,v in backup['byESPNId'].items()),3051)
        # These former fallback IDs are now reconciled against the site's own V4 prices.
        self.assertTrue(all(pid in staged['byESPNId'] for pid in FALLBACKS))
        self.assertEqual(staged['byESPNId']['4848644'],158642)
        self.assertEqual(staged['byESPNId']['5281366'],791196)
        self.assertEqual(staged['byESPNId']['5176309'],2381092)
        self.assertEqual(staged['byESPNId']['5241334'],296117)
        self.assertEqual(staged['byESPNId']['5240585'],87689)
        self.assertEqual(staged['byESPNId']['5176308'],75829)
        self.assertEqual(staged['byESPNId']['5243370'],20000)
        self.assertEqual(staged['byESPNId']['5313432'],20000)
        self.assertEqual(rookies['byESPNId']['5142731'],3300000)
        self.assertEqual(rookies['byESPNId']['5144523'],1576600)
        self.assertEqual(sum(x=='SITE_UNMODELED_PROVISIONAL_50000' for x in others['methodByESPNId'].values()),805)
        self.assertEqual(sum(x=='LEGACY_MODEL_PRESEASON_PRESERVED' for x in others['methodByESPNId'].values()),733)
    def test_no_absolute_repricing_through_auxiliary_model(self):
        c={'math':math,'FLOOR':20000,'num':lambda x:float(x),'clamp':lambda x,a,b:max(a,min(b,x))}
        f=isolated_function(ENGINE,'relative_v4_update',c)
        self.assertEqual(f(900000,600000,600000,.91),900000)
        self.assertEqual(f(900000,900000,600000,0.),900000)
        self.assertTrue(1200000<f(900000,900000,600000,.91)<1400000)
        # A large auxiliary disagreement must be bounded, not publish an
        # unbounded price or erase the last legitimate price with an exception.
        self.assertEqual(f(900000,8000000,600000,.20),
                         round(900000*4**.20))
    def test_preseason_reference_context_is_same_target_team(self):
        c={'num':lambda x:float(x or 0),
          'stabilized_virtual_season':lambda prior,second,year:({'teamId':'old','season':year},.2)}
        f=isolated_function(ENGINE,'comparable_virtual_reference',c)
        obj=f({'gp':30,'minutes':800},2027,'new-team')
        self.assertEqual(obj['teamId'],'new-team')
        self.assertEqual(obj['season'],2027)

if __name__=="__main__": unittest.main()
