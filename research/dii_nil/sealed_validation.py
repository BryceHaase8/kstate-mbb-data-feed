"""Completed-cohort reverse sensitivity only; no fit/tune on these outcomes.
Encrypted data-only transport; no plaintext data or model output logged.
"""
import json,math,pathlib,struct,sys
from sealed_pilot import receiver,open_envelope,seal_output,make_row,un64,ROOT,NIL
FIELDS='mpg start_rate fga40 fta40 three_share two_pct three_pct ft_pct reb40 ast40 stl40 blk40 tov40 oreb_share pf40'.split()
SCALES=[100,1000,100,100,1000,1000,1000,1000,100,100,100,100,100,1000,100]
POS=['Unknown','G','F','C','G/F','F/G','F/C','C/F']
FMT=struct.Struct('<IHBHB15H')
def main():
    p=open_envelope(receiver(),json.loads((ROOT/'research/dii_nil/validation_sealed.json').read_text()))
    assert p['schema']==2 and 1<=p['count']<=173
    data=un64(p['packed']);assert len(data)==FMT.size*p['count']
    sys.path.insert(0,str(NIL))
    import joblib
    from nil_season_engine import score_model
    from features import feat
    from season_features import enrich
    asset=joblib.load(NIL/'nil_estimation_model_core_shadow.joblib')
    assert asset.get('type')=='catboost'
    def score(row,ctx):
        assert set(asset['features'])<=set(enrich(feat(row,[],ctx),row,[],2026,ctx))
        return score_model(asset,row,[],2026,ctx)
    facts=json.loads((ROOT/'public/portal_factual_data.json').read_text())['players']
    teams=json.loads((NIL/'source_data/torvik_team_context.json').read_text())['teams']['2026']['teams']
    v4=json.loads((ROOT/'public/stock_watch/v4_preseason_2027_candidate.json').read_text())['byESPNId']
    results=[];seen=set()
    for pid,dest,gp,minutes,pos,*vals in FMT.iter_unpack(data):
        assert pid not in seen;seen.add(pid);pid=str(pid);dest=str(dest)
        a=[r for r in facts.get(pid,{}).get('seasons',[]) if int(r.get('season') or 0)==2026 and float(r.get('gp') or 0)>0]
        if len(a)!=1 or str(a[0].get('teamId'))!=dest or int(a[0]['gp'])!=gp or abs(float(a[0]['minutes'])-minutes)>1 or dest not in teams:
            results.append([pid,'source_mismatch']);continue
        ctx=teams[dest];z=dict(zip(FIELDS,[v/s for v,s in zip(vals,SCALES)]))
        z['twoa40']=z['fga40']*(1-z['three_share']);z['threea40']=z['fga40']*z['three_share']
        z['twom40']=z['twoa40']*z['two_pct'];z['threem40']=z['threea40']*z['three_pct'];z['ftm40']=z['fta40']*z['ft_pct']
        z['pts40']=2*z['twom40']+3*z['threem40']+z['ftm40'];z['oreb40']=z['reb40']*z['oreb_share'];z['dreb40']=z['reb40']-z['oreb40']
        from sealed_pilot import FIELDS as FULL
        row=make_row([z[k] for k in FULL],gp,2026,POS[pos])
        actual=dict(a[0]);actual['position']=POS[pos]
        pred=score(row,ctx);actual_same_pos=score(actual,ctx);actual_native=score(a[0],ctx)
        sensitivity=[score(dict(row,position=q),ctx) for q in ('G','F','C')] if POS[pos]=='Unknown' else [pred]
        results.append([pid,'ok',pred,actual_same_pos,actual_native,v4.get(pid),min(sensitivity),max(sensitivity)])
    print('DII_VALIDATION_SEALED_RESULT='+json.dumps(seal_output({'schema':2,'records':results},p['reply']),separators=(',',':')))
    print('Completed-cohort validation finished; only sealed output emitted.')
if __name__=='__main__':
    try:main()
    except Exception:
        print('Validation failed closed; no private diagnostics emitted.')
        sys.exit(1)
