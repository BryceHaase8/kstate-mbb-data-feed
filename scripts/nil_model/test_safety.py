#!/usr/bin/env python3
"""Small deterministic safety checks for scheduled public NIL pricing updates."""
import json, tempfile, pathlib, copy
from nil_season_engine import player_weight, preview_rates
from record_stock_history import record

def test():
    assert player_weight(0,0,700,30)[0]==0
    assert player_weight(5,150,700,30)[0]>player_weight(5,30,700,30)[0]
    assert player_weight(30,900,700,30)[0]>.90
    assert .74<player_weight(30,180,700,30)[0]<.85
    old={'minutes':600,'gp':25,'gs':10,'three_pm':48,'three_pa':140,'two_pm':85,'two_pa':170,'fta':67,'ftm':46}
    new={'minutes':31,'gp':1,'gs':1,'three_pm':5,'three_pa':7,'two_pm':2,'two_pa':5,'fta':4,'ftm':3}
    pct=preview_rates(new,old)['three_pct']
    assert .32<pct<.46, pct # hot week cannot become a 71% shooting prior
    with tempfile.TemporaryDirectory() as t:
        p=pathlib.Path(t);(p/'stock').mkdir();ids=[str(4000000+i) for i in range(1200)]
        baseline={pid:150000 for pid in ids}
        (p/'stock/preseason_2027.json').write_text(json.dumps({'schemaVersion':1,'season':2027,'asOf':'2026-10-24','byESPNId':baseline}))
        (p/'stock/manifest_2027.json').write_text(json.dumps({'schemaVersion':1,'season':2027,'dates':[],'months':[]}))
        def candidate(day,updated):
            rows={id:{'preseason':150000,'value':(170000 if id==ids[0] and updated else 150000),'games':1 if updated else 0,'status':'UPDATED' if updated else 'PRESEASON_BASELINE'} for id in ids}
            (p/'candidate.json').write_text(json.dumps({'schemaVersion':1,'model':'NIL Estimation Model','season':2027,'policyVersion':3,'generatedAt':day+'T00:00:00Z','playerCount':len(rows),'byESPNId':rows}))
            return p/'candidate.json'
        assert not record(candidate('2026-10-25',False),p/'stock')['appended']
        assert record(candidate('2026-11-05',True),p/'stock')['appended']
        assert record(candidate('2026-11-05',True),p/'stock')['appended'] # same calendar day updates in place
        manifest=json.loads((p/'stock/manifest_2027.json').read_text())
        assert manifest['dates']==['2026-11-05']
        month=json.loads((p/'stock/2026-11.json').read_text())
        assert month['byESPNId'][ids[0]]==[170000]
        assert month['byESPNId'][ids[1]]==[150000]
        try:record(candidate('2026-11-04',True),p/'stock');assert False,'Backfilled older history'
        except ValueError:pass
        # A methodology transition cannot replace an existing calendar row.
        old_path=p/'old.json'
        old_model=json.loads(candidate('2026-11-05',True).read_text())
        old_model['release']='old-method'
        old_path.write_text(json.dumps(old_model))
        def new_candidate(day,price=210000):
            target=candidate(day,True)
            doc=json.loads(target.read_text())
            doc['release']='new-method'
            doc['byESPNId'][ids[0]]['value']=price
            target.write_text(json.dumps(doc))
            return target
        stock=p/'stock'
        snapshot=lambda: {x.name:x.read_bytes() for x in stock.iterdir() if x.is_file()}
        before=snapshot()
        try:
            record(new_candidate('2026-11-05'),stock,previous_model_file=old_path)
        except ValueError as exc:
            assert str(exc)=='NIL model transition must begin on a new calendar snapshot date'
        else:
            raise AssertionError('Same-day model transition incorrectly accepted')
        assert snapshot()==before,'Failed transition modified existing history'
        assert record(new_candidate('2026-11-06'),stock,previous_model_file=old_path)['appended']
        manifest=json.loads((stock/'manifest_2027.json').read_text())
        assert manifest['dates']==['2026-11-05','2026-11-06']
        assert manifest['modelTransitions']==[{'date':'2026-11-06','fromRelease':'old-method','toRelease':'new-method','reason':'IN_SEASON_NIL_MODEL_RECALIBRATION','shortPeriodComparisonPolicy':'NOT_COMPARABLE_ACROSS_VERSION'}]
        assert json.loads((stock/'2026-11.json').read_text())['byESPNId'][ids[0]]==[170000,210000]
        assert (stock/'preseason_2027.json').read_bytes()==before['preseason_2027.json']
        assert record(new_candidate('2026-11-06',215000),stock,previous_model_file=old_path)['appended']
        assert json.loads((stock/'manifest_2027.json').read_text())['modelTransitions']==manifest['modelTransitions']
        assert json.loads((stock/'2026-11.json').read_text())['byESPNId'][ids[0]]==[170000,215000]
    print('PASS model evidence weights, shooting stability, immutable stock history, same-day idempotence')

if __name__=='__main__':test()
