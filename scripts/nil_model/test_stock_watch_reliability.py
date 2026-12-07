#!/usr/bin/env python3
"""Deterministic guardrails for adaptive NIL updates; no private model or writes."""
import json
import math
import pathlib
import tempfile
from nil_season_engine import (
    hold_last_valid_price, load_last_valid_stock_prices, player_weight,
    relative_limit_for_role, relative_v4_update,
)


def test_relative_movement():
    base = 600_000
    # The old accepted region must remain numerically identical.
    for raw in (0.26, .5, 1, 1.25, 3, 3.99):
        for weight in (.02, .35, .65, .90):
            expected = round(base * raw ** weight)
            observed = relative_v4_update(base, raw, 1, weight, cap=12)
            assert observed == expected, (raw, weight, observed, expected)
    # Rejection is replaced by bounded, monotonic evidence on both sides.
    up = [relative_v4_update(base, r, 1, .6, cap=12) for r in (4, 5, 9, 100, 1000)]
    down = [relative_v4_update(base, 1, r, .6, cap=12) for r in (4, 5, 9, 100, 1000)]
    assert all(a < b for a,b in zip(up,up[1:])), up
    assert all(a > b for a,b in zip(down,down[1:])), down
    assert up[-1] <= round(base*12**.6)
    assert down[-1] >= round(base/12**.6)
    assert relative_v4_update(base, 1000, 1, .10, cap=4) <= round(base*4**.10)
    for raw in (-1,0):
        try: relative_v4_update(base,raw,1,.5)
        except ValueError: pass
        else: raise AssertionError('Non-positive relative input accepted')


def test_role_evidence():
    vice_current = {'mpg':21.33,'ppg':12.44}
    vice_prior = {'mpg':5.4,'ppg':1.97}
    assert relative_limit_for_role(vice_current,vice_prior,9,192)==12
    assert relative_limit_for_role(vice_current,vice_prior,1,20)==4
    assert relative_limit_for_role({'mpg':29,'ppg':12},{'mpg':28,'ppg':11},9,260)==4
    assert relative_limit_for_role({'mpg':10.3,'ppg':3},{'mpg':26.4,'ppg':14.9},10,103)==12
    assert player_weight(0,0,162,30)[0]==0
    assert relative_v4_update(74280,40,1,.62579,cap=12)>200_000
    assert relative_v4_update(2_030_619,1,30,.44286,cap=12)<1_400_000


def test_preserve_from_history():
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp)
        (root/'manifest_2027.json').write_text(json.dumps({
            'schemaVersion':1,'season':2027,'months':['2026-11','2026-12']}))
        (root/'2026-11.json').write_text(json.dumps({
            'schemaVersion':1,'season':2027,'month':'2026-11','dates':['2026-11-02','2026-11-17'],
            'byESPNId':{'5175357':[74280,100342],'4873086':[1714103,1810000]}}))
        (root/'2026-12.json').write_text(json.dumps({
            'schemaVersion':1,'season':2027,'month':'2026-12','dates':['2026-12-05','2026-12-06'],
            'byESPNId':{'5175357':[74280,74280],'4873086':[3687150,1714103]}}))
        anchor={'5175357':74280,'4873086':1714103}
        history=load_last_valid_stock_prices(root,anchor,'2026-12-06')
        previous={'generatedAt':'2026-12-06T00:00:00Z','byESPNId':{
            '5175357':{'preseason':74280,'value':74280,'status':'PRESEASON_BASELINE'},
            '4873086':{'preseason':1714103,'value':1714103,'status':'PRESEASON_BASELINE'}}}
        assert hold_last_valid_price('5175357',74280,previous,history)==(100342,'2026-11-17')
        assert hold_last_valid_price('4873086',1714103,previous,history)==(3687150,'2026-12-05')
        previous['byESPNId']['5175357']['status']='UPDATED'
        previous['byESPNId']['5175357']['value']=160000
        assert hold_last_valid_price('5175357',74280,previous,history)==(160000,'2026-12-06')
        # Consecutive incomplete refreshes retain the exact held price and
        # original evidence date, even if zero games reconcile on that date.
        previous['generatedAt']='2026-12-07T00:00:00Z'
        previous['byESPNId']['5175357'].update(status='HELD_LAST_VALID',games=0,holdSourceDate='2026-12-06')
        assert hold_last_valid_price('5175357',74280,previous,history)==(160000,'2026-12-06')
        previous['generatedAt']='2026-12-08T00:00:00Z'
        assert hold_last_valid_price('5175357',74280,previous,history)==(160000,'2026-12-06')
        assert hold_last_valid_price('5175357',99999,previous,{})==(99999,None)
        assert hold_last_valid_price('9999999',50000,previous,history)==(50000,None)


if __name__=='__main__':
    test_relative_movement()
    test_role_evidence()
    test_preserve_from_history()
    print('PASS: legacy accepted pricing unchanged, adaptive limits monotonic, short samples guarded, last validated ESPN-ID price preserved')
